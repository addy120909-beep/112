from __future__ import annotations

import argparse
import json
import os
import signal
import sys
import time
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from trading_system.execution.okx_client import OKXAPIError, OKXClient, OKXClientConfig, load_dotenv
from trading_system.live.auto_strategy import TrendSignal, detect_trend_signal
from trading_system.live.market_features import MarketFeatures, calculate_market_features
from trading_system.live.trade_journal import TradeJournal
from trading_system.live.trade_memory import TradeMemory
from trading_system.shared.market_data import CandleViewData


SYMBOLS = {
    "BTC": "BTC-USDT-SWAP",
    "ETH": "ETH-USDT-SWAP",
}


@dataclass
class ManagedPosition:
    inst_id: str
    side: str
    size: float
    initial_size: float
    entry_price: float
    leverage: float
    stop_loss: float
    take_profit: float
    trade_id: str
    adds: int = 0
    stop_moved_to_break_even: bool = False
    last_add_price: float = 0.0
    last_add_at: float = 0.0


class OKXDemoAutoTrader:
    def __init__(self, args: argparse.Namespace) -> None:
        self.args = args
        self.stop_requested = False
        self.simulated_trading = bool(getattr(args, "simulated_trading", True))
        self.client = self._make_client()
        self.journal = TradeJournal(args.log_dir)
        self.trade_memory = TradeMemory(args.memory_db)
        self.managed: dict[str, ManagedPosition] = {}
        self.last_signal_at: dict[str, float] = {}
        self.last_position_heartbeat_at: dict[str, float] = {}
        self.last_open_interest: dict[str, float] = {}
        self.instrument_specs: dict[str, dict[str, float | str]] = {}
        self.last_report_date = datetime.now().date()
        self.next_weekly_at = datetime.now() + timedelta(days=7)

    def run(self) -> None:
        self._assert_credentials()
        if self.simulated_trading:
            self._assert_demo_mode()
        else:
            self._assert_production_mode()
        started = datetime.now()
        deadline = started + timedelta(seconds=self.args.duration_seconds)
        self.journal.event(
            "demo_autotrader_started",
            started_at=started.isoformat(timespec="seconds"),
            deadline=deadline.isoformat(timespec="seconds"),
            symbols=SYMBOLS,
            memory_db=str(self.args.memory_db),
            strategy_profile=self.args.strategy_profile,
            min_leverage=self.args.min_leverage,
            max_leverage=self.args.max_leverage,
            margin_fraction=self.args.margin_fraction,
        )
        self._write_strategy_runtime_state(started, deadline)
        self._bootstrap_state()

        while datetime.now() < deadline and not self.stop_requested:
            try:
                self._record_equity()
                positions = self._fetch_positions()
                if positions:
                    self._monitor_exits(positions)
                else:
                    self._scan_signals()
                self._scheduled_reports()
                time.sleep(self.args.poll_seconds)
            except KeyboardInterrupt:
                self.stop_requested = True
            except Exception as exc:
                self.journal.event("exception", error=str(exc), kind=type(exc).__name__)
                self._reconnect()
                time.sleep(self.args.error_sleep_seconds)

        self.journal.write_report("日报")
        self.journal.write_report("周报")
        self.journal.event("demo_autotrader_stopped", stopped_at=datetime.now().isoformat(timespec="seconds"))

    def _bootstrap_state(self) -> None:
        account = self.client.get_balance("USDT")
        positions = self.client.get_positions(inst_type="SWAP")
        self.journal.event("bootstrap_account", response=account)
        self.journal.event("bootstrap_positions", response=positions)
        self._record_equity(account)

    def _scan_signals(self) -> None:
        for symbol, inst_id in SYMBOLS.items():
            if time.monotonic() - self.last_signal_at.get(inst_id, 0.0) < self.args.trade_cooldown_seconds:
                continue
            candles = self._fetch_candles(inst_id)
            features = calculate_market_features(candles)
            signal = self._detect_signal(symbol, inst_id, candles, features)
            if signal is None:
                self.journal.event(
                    "signal_scan",
                    inst_id=inst_id,
                    symbol=symbol,
                    status="no_signal",
                    ema=features.ema,
                    ema20=features.ema20,
                    ema60=features.ema60,
                    rsi=features.rsi,
                    atr=features.atr,
                    volume=features.volume,
                    candles=len(candles),
                )
                continue
            funding_rate = self._funding_rate(inst_id)
            oi_change = self._open_interest_change(inst_id)
            if not self._signal_allowed(signal, candles, features, funding_rate):
                self.journal.event(
                    "signal_rejected",
                    inst_id=inst_id,
                    symbol=symbol,
                    side=signal.side,
                    reason="aggressive_filter",
                    ema20=features.ema20,
                    ema60=features.ema60,
                    rsi=features.rsi,
                    atr=features.atr,
                    volume=features.volume,
                    funding_rate=funding_rate,
                )
                continue
            self.last_signal_at[inst_id] = time.monotonic()
            self.journal.signal(
                ts=datetime.now().isoformat(timespec="seconds"),
                inst_id=signal.inst_id,
                symbol=signal.symbol,
                side=signal.side,
                price=signal.price,
                reason=signal.reason,
                ema=features.ema,
                rsi=features.rsi,
                atr=features.atr,
                volume=features.volume,
                funding_rate=funding_rate,
                oi_change=oi_change,
            )
            self._open(signal, features, funding_rate, oi_change)
            break

    def _open(
        self,
        signal: TrendSignal,
        features: MarketFeatures,
        funding_rate: float,
        oi_change: float,
    ) -> None:
        client_order_id = self._client_order_id("op", signal.inst_id)
        pos_side = self._pos_side_for_order(signal.side)
        selected_leverage = self._selected_leverage(signal, features)
        effective_leverage = self._set_leverage_with_fallback(
            inst_id=signal.inst_id,
            selected_leverage=selected_leverage,
            pos_side=pos_side,
        )
        leverage = str(effective_leverage)
        size = self._order_size(signal.inst_id, signal.price, float(leverage))
        response = self.client.place_order(
            inst_id=signal.inst_id,
            side=signal.side,
            size=size,
            order_type="market",
            margin_mode=self.args.margin_mode,
            client_order_id=client_order_id,
            pos_side=pos_side,
        )
        order_id = self._first_data(response).get("ordId", "")
        self.journal.order(
            ts=datetime.now().isoformat(timespec="seconds"),
            action="open_order",
            inst_id=signal.inst_id,
            side=signal.side,
            size=size,
            price=signal.price,
            status="sent",
            order_id=order_id,
            client_order_id=client_order_id,
            reason=signal.reason,
        )
        time.sleep(self.args.after_order_sleep_seconds)
        fill_price, fee = self._log_fills(signal.inst_id, order_id)
        entry_price = fill_price or signal.price
        stop_loss, take_profit = self._risk_prices(signal.side, entry_price, features)
        trade_id = client_order_id
        size_float = float(size)
        self.managed[signal.inst_id] = ManagedPosition(
            inst_id=signal.inst_id,
            side=signal.side,
            size=size_float,
            initial_size=size_float,
            entry_price=entry_price,
            leverage=float(leverage),
            stop_loss=stop_loss,
            take_profit=take_profit,
            trade_id=trade_id,
            last_add_price=entry_price,
        )
        self.journal.open_trade(
            trade_id=trade_id,
            inst_id=signal.inst_id,
            side=signal.side,
            entry_price=entry_price,
            size=size_float,
            leverage=float(leverage),
        )
        self.trade_memory.open_trade(
            trade_id=trade_id,
            symbol=signal.inst_id,
            direction=signal.side,
            leverage=float(leverage),
            entry_price=entry_price,
            stop_loss_price=stop_loss,
            take_profit_price=take_profit,
            signal_source=signal.reason,
            ema=features.ema,
            ema20=features.ema20,
            ema60=features.ema60,
            rsi=features.rsi,
            atr=features.atr,
            volume=features.volume,
            funding_rate=funding_rate,
            oi_change=oi_change,
            raw_json=str(
                {
                    "order_id": order_id,
                    "client_order_id": client_order_id,
                    "fee": fee,
                    "strategy_profile": self.args.strategy_profile,
                    "margin_fraction": self.args.margin_fraction,
                }
            ),
        )
        self.journal.event(
            "position_opened",
            inst_id=signal.inst_id,
            entry_price=entry_price,
            stop_loss=stop_loss,
            take_profit=take_profit,
            leverage=leverage,
            selected_leverage=selected_leverage,
            size=size,
            strategy_profile=self.args.strategy_profile,
            fee=fee,
        )

    def _monitor_exits(self, positions: list[dict[str, Any]]) -> None:
        for position in positions:
            inst_id = str(position.get("instId", ""))
            managed = self.managed.get(inst_id)
            if managed is None:
                managed = self._managed_from_position(position)
                if managed:
                    self.managed[inst_id] = managed
            if managed is None:
                continue
            last_price = self._to_float(position.get("markPx") or position.get("last"))
            if last_price <= 0:
                last_price = self._ticker_price(inst_id)
            if last_price <= 0:
                continue
            unrealized_pnl = self._unrealized_pnl(managed, last_price)
            self.trade_memory.update_unrealized(managed.trade_id, unrealized_pnl)
            self._record_position_heartbeat(position, managed, last_price, unrealized_pnl)
            self._maybe_move_stop_to_break_even(managed, last_price)
            self._maybe_pyramid(managed, last_price)
            if managed.side == "buy":
                if last_price <= managed.stop_loss:
                    self._close(managed, "stop_loss", last_price)
                elif last_price >= managed.take_profit:
                    self._close(managed, "take_profit", last_price)
            else:
                if last_price >= managed.stop_loss:
                    self._close(managed, "stop_loss", last_price)
                elif last_price <= managed.take_profit:
                    self._close(managed, "take_profit", last_price)

    def _record_position_heartbeat(
        self,
        position: dict[str, Any],
        managed: ManagedPosition,
        last_price: float,
        unrealized_pnl: float,
    ) -> None:
        now = time.monotonic()
        if now - self.last_position_heartbeat_at.get(managed.inst_id, 0.0) < 15:
            return
        self.last_position_heartbeat_at[managed.inst_id] = now
        position_payload = {
            **position,
            "markPx": position.get("markPx") or str(last_price),
            "stopLoss": managed.stop_loss,
            "takeProfit": managed.take_profit,
            "managedSide": managed.side,
            "managedTradeId": managed.trade_id,
            "managedLeverage": managed.leverage,
            "unrealizedPnlCalc": unrealized_pnl,
        }
        self.journal.event(
            "position_heartbeat",
            inst_id=managed.inst_id,
            position=position_payload,
        )

    def _close(self, managed: ManagedPosition, reason: str, price: float) -> None:
        client_order_id = self._client_order_id("cl", managed.inst_id)
        pos_side = self._pos_side_for_order(managed.side)
        try:
            response = self.client.close_position(
                inst_id=managed.inst_id,
                margin_mode=self.args.margin_mode,
                pos_side=pos_side,
                client_order_id=client_order_id,
            )
        except OKXAPIError:
            response = self.client.place_order(
                inst_id=managed.inst_id,
                side="sell" if managed.side == "buy" else "buy",
                size=str(managed.size),
                order_type="market",
                margin_mode=self.args.margin_mode,
                client_order_id=client_order_id,
                pos_side=pos_side,
                reduce_only=True,
            )
        order_id = self._first_data(response).get("ordId", "")
        self.journal.order(
            ts=datetime.now().isoformat(timespec="seconds"),
            action="close_order",
            inst_id=managed.inst_id,
            side="sell" if managed.side == "buy" else "buy",
            size=managed.size,
            price=price,
            status="sent",
            order_id=order_id,
            client_order_id=client_order_id,
            reason=reason,
        )
        time.sleep(self.args.after_order_sleep_seconds)
        fill_price, fee = self._log_fills(managed.inst_id, order_id)
        funding = self._funding_amount()
        final_price = fill_price or price
        final_pnl = self._unrealized_pnl(managed, final_price) + funding - abs(fee)
        self.journal.close_trade(
            inst_id=managed.inst_id,
            exit_price=final_price,
            reason=reason,
            fees=abs(fee),
            funding=funding,
        )
        self.trade_memory.close_trade(
            trade_id=managed.trade_id,
            exit_price=final_price,
            final_pnl=final_pnl,
        )
        self.managed.pop(managed.inst_id, None)

    def _fetch_candles(self, inst_id: str) -> list[CandleViewData]:
        response = self.client.get_candles(inst_id=inst_id, bar=self.args.bar, limit=120)
        rows = list(reversed(response.get("data") or []))
        candles: list[CandleViewData] = []
        for row in rows:
            candles.append(
                CandleViewData(
                    timestamp=str(row[0]),
                    open=float(row[1]),
                    high=float(row[2]),
                    low=float(row[3]),
                    close=float(row[4]),
                    volume=float(row[5]),
                )
            )
        return candles

    def _fetch_positions(self) -> list[dict[str, Any]]:
        response = self.client.get_positions(inst_type="SWAP")
        positions = []
        for position in response.get("data") or []:
            if self._to_float(position.get("pos")) != 0:
                positions.append(position)
        return positions

    def _detect_signal(
        self,
        symbol: str,
        inst_id: str,
        candles: list[CandleViewData],
        features: MarketFeatures,
    ) -> TrendSignal | None:
        signal = detect_trend_signal(symbol, inst_id, candles)
        if signal is not None or self.args.strategy_profile != "learning_sampler":
            return signal
        if len(candles) < 70:
            return None
        closes = [candle.close for candle in candles]
        highs = [candle.high for candle in candles]
        lows = [candle.low for candle in candles]
        last_close = closes[-1]
        previous_close = closes[-2]
        recent_high = max(highs[-12:-1])
        recent_low = min(lows[-12:-1])
        recent_range_pct = (max(highs[-20:]) - min(lows[-20:])) / last_close if last_close else 0.0
        min_range_pct = 0.0004 if self.args.strategy_profile == "learning_sampler" else 0.001
        if last_close <= 0 or recent_range_pct < min_range_pct:
            return None

        if features.ema20 > features.ema60:
            if last_close > features.ema20 and 48 <= features.rsi <= 72:
                return TrendSignal(inst_id, symbol, "buy", last_close, "learning_sampler:ema_trend_follow")
            if previous_close < features.ema20 <= last_close and 42 <= features.rsi <= 68:
                return TrendSignal(inst_id, symbol, "buy", last_close, "learning_sampler:pullback_reclaim_ema20")
            if last_close >= recent_high and 45 <= features.rsi <= 76:
                return TrendSignal(inst_id, symbol, "buy", last_close, "learning_sampler:micro_breakout")
        if features.ema20 < features.ema60:
            if last_close < features.ema20 and 28 <= features.rsi <= 52:
                return TrendSignal(inst_id, symbol, "sell", last_close, "learning_sampler:ema_trend_follow")
            if previous_close > features.ema20 >= last_close and 32 <= features.rsi <= 58:
                return TrendSignal(inst_id, symbol, "sell", last_close, "learning_sampler:pullback_reject_ema20")
            if last_close <= recent_low and 24 <= features.rsi <= 55:
                return TrendSignal(inst_id, symbol, "sell", last_close, "learning_sampler:micro_breakdown")

        distance_from_ema20 = abs(last_close - features.ema20) / last_close
        if distance_from_ema20 >= 0.002:
            if features.rsi <= 30 and last_close > features.ema60:
                return TrendSignal(inst_id, symbol, "buy", last_close, "learning_sampler:rsi_reversion_probe")
            if features.rsi >= 70 and last_close < features.ema60:
                return TrendSignal(inst_id, symbol, "sell", last_close, "learning_sampler:rsi_reversion_probe")
        six_bar_momentum = (last_close - closes[-6]) / closes[-6] if closes[-6] else 0.0
        if abs(six_bar_momentum) >= 0.00025 and 35 <= features.rsi <= 68:
            side = "buy" if six_bar_momentum > 0 else "sell"
            return TrendSignal(inst_id, symbol, side, last_close, "learning_sampler:momentum_probe")
        if features.ema20 >= features.ema60 and 38 <= features.rsi <= 74:
            return TrendSignal(inst_id, symbol, "buy", last_close, "learning_sampler:trend_probe")
        if features.ema20 < features.ema60 and 26 <= features.rsi <= 62:
            return TrendSignal(inst_id, symbol, "sell", last_close, "learning_sampler:trend_probe")
        return None

    def _record_equity(self, response: dict[str, Any] | None = None) -> None:
        response = response or self.client.get_balance("USDT")
        data = self._first_data(response)
        self.journal.equity(self._to_float(data.get("totalEq")))

    def _scheduled_reports(self) -> None:
        now = datetime.now()
        if now.hour == 23 and now.minute >= 59 and self.last_report_date != now.date():
            self.journal.write_report("日报", now.date())
            self.last_report_date = now.date()
        if now >= self.next_weekly_at:
            self.journal.write_report("周报", now.date())
            self.next_weekly_at = now + timedelta(days=7)

    def _log_fills(self, inst_id: str, order_id: str) -> tuple[float, float]:
        if not order_id:
            return 0.0, 0.0
        response = self.client.get_fills(inst_id=inst_id, order_id=order_id, limit=20)
        fills = response.get("data") or []
        weighted_notional = 0.0
        total_size = 0.0
        total_fee = 0.0
        for fill in fills:
            fill_price = self._to_float(fill.get("fillPx"))
            fill_size = self._to_float(fill.get("fillSz"))
            fee = self._to_float(fill.get("fee"))
            weighted_notional += fill_price * fill_size
            total_size += fill_size
            total_fee += fee
            self.journal.fill(
                ts=datetime.now().isoformat(timespec="seconds"),
                inst_id=inst_id,
                ord_id=order_id,
                side=fill.get("side", ""),
                fill_px=fill.get("fillPx", ""),
                fill_sz=fill.get("fillSz", ""),
                fee=fill.get("fee", ""),
                fee_ccy=fill.get("feeCcy", ""),
            )
        average_price = weighted_notional / total_size if total_size else 0.0
        return average_price, abs(total_fee)

    def _funding_amount(self) -> float:
        try:
            response = self.client.get_account_bills(limit=100)
        except Exception as exc:
            self.journal.event("funding_query_failed", error=str(exc))
            return 0.0
        total = 0.0
        for item in response.get("data") or []:
            text = " ".join(str(value).lower() for value in item.values())
            if "funding" in text or item.get("type") == "8":
                total += self._to_float(item.get("balChg") or item.get("pnl"))
        return total

    def _managed_from_position(self, position: dict[str, Any]) -> ManagedPosition | None:
        inst_id = str(position.get("instId", ""))
        entry_price = self._to_float(position.get("avgPx") or position.get("openAvgPx"))
        size = abs(self._to_float(position.get("pos")))
        if not inst_id or entry_price <= 0 or size <= 0:
            return None
        pos_side = str(position.get("posSide") or position.get("side") or "long").lower()
        side = "sell" if pos_side in {"short", "sell"} else "buy"
        stop_loss, take_profit = self._risk_prices(side, entry_price)
        return ManagedPosition(
            inst_id=inst_id,
            side=side,
            size=size,
            initial_size=size,
            entry_price=entry_price,
            leverage=self._to_float(position.get("lever")),
            stop_loss=stop_loss,
            take_profit=take_profit,
            trade_id=f"restored{int(time.time())}",
            last_add_price=entry_price,
        )

    def _risk_prices(
        self,
        side: str,
        entry_price: float,
        features: MarketFeatures | None = None,
    ) -> tuple[float, float]:
        if self._is_high_leverage_profile():
            atr_pct = (features.atr / entry_price) if features and entry_price else self.args.stop_loss_pct
            stop_pct = self._clamp(
                atr_pct * self.args.aggressive_atr_stop_mult,
                self.args.aggressive_min_stop_pct,
                self.args.aggressive_max_stop_pct,
            )
            take_pct = stop_pct * self.args.aggressive_reward_r
            if side == "sell":
                return entry_price * (1 + stop_pct), entry_price * (1 - take_pct)
            return entry_price * (1 - stop_pct), entry_price * (1 + take_pct)
        if side == "sell":
            return (
                entry_price * (1 + self.args.stop_loss_pct),
                entry_price * (1 - self.args.take_profit_pct),
            )
        return (
            entry_price * (1 - self.args.stop_loss_pct),
            entry_price * (1 + self.args.take_profit_pct),
        )

    def _ticker_price(self, inst_id: str) -> float:
        data = self._first_data(self.client.get_ticker(inst_id))
        return self._to_float(data.get("last"))

    def _funding_rate(self, inst_id: str) -> float:
        try:
            data = self._first_data(self.client.get_funding_rate(inst_id))
            return self._to_float(data.get("fundingRate"))
        except Exception as exc:
            self.journal.event("funding_rate_query_failed", inst_id=inst_id, error=str(exc))
            return 0.0

    def _open_interest_change(self, inst_id: str) -> float:
        try:
            data = self._first_data(self.client.get_open_interest(inst_id=inst_id))
            current = self._to_float(data.get("oi") or data.get("oiCcy"))
            previous = self.last_open_interest.get(inst_id)
            self.last_open_interest[inst_id] = current
            if previous is None:
                return 0.0
            return current - previous
        except Exception as exc:
            self.journal.event("open_interest_query_failed", inst_id=inst_id, error=str(exc))
            return 0.0

    def _unrealized_pnl(self, managed: ManagedPosition, current_price: float) -> float:
        direction = 1 if managed.side == "buy" else -1
        return direction * (current_price - managed.entry_price) * managed.size

    def _reconnect(self) -> None:
        self.client = self._make_client()
        self.journal.event("api_reconnected")

    def _write_strategy_runtime_state(self, started: datetime, deadline: datetime) -> None:
        runtime_dir = ROOT / "runtime"
        runtime_dir.mkdir(parents=True, exist_ok=True)
        state = {
            "updated_at": datetime.now().isoformat(timespec="seconds"),
            "started_at": started.isoformat(timespec="seconds"),
            "deadline_at": deadline.isoformat(timespec="seconds"),
            "strategy_profile": self.args.strategy_profile,
            "simulated_trading": self.simulated_trading,
            "symbols": list(SYMBOLS.values()),
            "leverage": self.args.leverage,
            "min_leverage": self.args.min_leverage,
            "max_leverage": self.args.max_leverage,
            "margin_fraction": self.args.margin_fraction,
            "stop_loss": (
                f"ATR*{self.args.aggressive_atr_stop_mult}, "
                f"{self.args.aggressive_min_stop_pct * 100:.2f}%"
                f"-{self.args.aggressive_max_stop_pct * 100:.2f}%"
                if self._is_high_leverage_profile()
                else f"{self.args.stop_loss_pct * 100:.2f}%"
            ),
            "take_profit": (
                f"{self.args.aggressive_reward_r:.2f}R"
                if self._is_high_leverage_profile()
                else f"{self.args.take_profit_pct * 100:.2f}%"
            ),
            "pyramid": (
                f"最多{self.args.aggressive_max_adds}次，"
                f"{self.args.aggressive_pyramid_trigger_r:.2f}R触发，"
                f"加{self.args.aggressive_pyramid_fraction * 100:.0f}%"
                if self._is_high_leverage_profile()
                else "关闭"
            ),
        }
        (runtime_dir / "strategy_runtime_state.json").write_text(
            json.dumps(state, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    def _make_client(self) -> OKXClient:
        return OKXClient(
            config=OKXClientConfig(
                simulated_trading=self.simulated_trading,
                timeout=self.args.timeout,
                max_retries=self.args.max_retries,
                retry_delay_seconds=self.args.retry_delay_seconds,
            )
        )

    def _order_size(self, inst_id: str, price: float = 0.0, leverage: float = 0.0) -> str:
        if self._is_high_leverage_profile():
            return self._aggressive_order_size(inst_id, price, leverage)
        env_key = f"OKX_{inst_id.split('-')[0]}_ORDER_SIZE"
        return os.getenv(env_key, os.getenv("OKX_AUTO_ORDER_SIZE", "1")).strip()

    def _aggressive_order_size(self, inst_id: str, price: float, leverage: float) -> str:
        specs = self._instrument_specs(inst_id)
        price = price or self._ticker_price(inst_id)
        equity = self._account_equity()
        margin = equity * self.args.margin_fraction
        target_notional = margin * leverage
        contract_notional = self._contract_notional(specs, price)
        raw_size = target_notional / contract_notional if contract_notional else 0.0
        size = self._floor_to_step(raw_size, float(specs["lot_sz"]))
        size = max(size, float(specs["min_sz"]))
        return self._format_size(size)

    def _instrument_specs(self, inst_id: str) -> dict[str, float | str]:
        if inst_id in self.instrument_specs:
            return self.instrument_specs[inst_id]
        data = self._first_data(self.client.get_instrument(inst_id))
        specs: dict[str, float | str] = {
            "ct_val": self._to_float(data.get("ctVal")) or 1.0,
            "lot_sz": self._to_float(data.get("lotSz")) or 1.0,
            "min_sz": self._to_float(data.get("minSz")) or self._to_float(data.get("lotSz")) or 1.0,
            "ct_val_ccy": str(data.get("ctValCcy") or ""),
        }
        self.instrument_specs[inst_id] = specs
        return specs

    def _contract_notional(self, specs: dict[str, float | str], price: float) -> float:
        ct_val = float(specs["ct_val"])
        ct_val_ccy = str(specs.get("ct_val_ccy") or "").upper()
        if ct_val_ccy in {"USDT", "USD"}:
            return ct_val
        return price * ct_val

    def _account_equity(self) -> float:
        data = self._first_data(self.client.get_balance("USDT"))
        total_equity = self._to_float(data.get("totalEq"))
        if total_equity > 0:
            return total_equity
        details = data.get("details") or []
        usdt = next((item for item in details if item.get("ccy") == "USDT"), {})
        return self._to_float(usdt.get("availEq") or usdt.get("availBal"))

    def _set_leverage_with_fallback(
        self,
        inst_id: str,
        selected_leverage: int,
        pos_side: str | None,
    ) -> int:
        candidates = [
            selected_leverage,
            self.args.max_leverage,
            self.args.min_leverage,
            50,
            30,
            20,
            10,
            5,
        ]
        tried: list[int] = []
        pos_side_candidates = [pos_side]
        if os.getenv("OKX_POSITION_MODE", "").lower() == "net":
            pos_side_candidates = ["net", None]
        for leverage in candidates:
            leverage = int(leverage)
            if leverage <= 0 or leverage in tried:
                continue
            tried.append(leverage)
            for leverage_pos_side in pos_side_candidates:
                try:
                    self.client.set_leverage(
                        inst_id=inst_id,
                        leverage=str(leverage),
                        margin_mode=self.args.margin_mode,
                        pos_side=leverage_pos_side,
                    )
                    self.journal.event(
                        "leverage_set",
                        inst_id=inst_id,
                        selected_leverage=selected_leverage,
                        effective_leverage=leverage,
                        margin_mode=self.args.margin_mode,
                        pos_side=leverage_pos_side or "",
                    )
                    return leverage
                except OKXAPIError as exc:
                    self.journal.event(
                        "leverage_set_failed",
                        inst_id=inst_id,
                        selected_leverage=selected_leverage,
                        attempted_leverage=leverage,
                        margin_mode=self.args.margin_mode,
                        pos_side=leverage_pos_side or "",
                        error=str(exc),
                    )
        if (
            os.getenv("OKX_DEMO_ONLY", "").strip() == "1"
            and os.getenv("OKX_SIMULATED_TRADING", "1").strip() != "0"
        ):
            fallback_leverage = min([value for value in tried if value > 0] or [selected_leverage])
            self.journal.event(
                "leverage_set_degraded_continue",
                inst_id=inst_id,
                selected_leverage=selected_leverage,
                effective_leverage=fallback_leverage,
                margin_mode=self.args.margin_mode,
                reason="OKX demo leverage endpoint rejected all attempts; continuing demo-only order observation.",
            )
            return fallback_leverage
        raise OKXAPIError(
            f"Unable to set leverage for {inst_id}; selected={selected_leverage}; tried={tried}"
        )

    def _selected_leverage(self, signal: TrendSignal, features: MarketFeatures) -> int:
        if not self._is_high_leverage_profile():
            return int(self.args.leverage)
        price = signal.price or 1.0
        ema_spread_pct = abs(features.ema20 - features.ema60) / price
        atr_pct = features.atr / price if price else 0.0
        leverage = self.args.min_leverage
        if ema_spread_pct >= 0.004 and 0.0015 <= atr_pct <= 0.006:
            leverage = self.args.max_leverage
        elif ema_spread_pct >= 0.0025:
            leverage = int((self.args.min_leverage + self.args.max_leverage) / 2)
        return int(self._clamp(leverage, self.args.min_leverage, self.args.max_leverage))

    def _signal_allowed(
        self,
        signal: TrendSignal,
        candles: list[CandleViewData],
        features: MarketFeatures,
        funding_rate: float,
    ) -> bool:
        if not self._is_high_leverage_profile():
            return True
        closes = [candle.close for candle in candles]
        highs = [candle.high for candle in candles]
        lows = [candle.low for candle in candles]
        volumes = [candle.volume for candle in candles]
        if len(closes) < 80:
            return False
        last_close = closes[-1]
        avg_volume = sum(volumes[-20:]) / 20 if len(volumes) >= 20 else features.volume
        recent_range_pct = (max(highs[-20:]) - min(lows[-20:])) / last_close if last_close else 0.0
        funding_limit = self.args.aggressive_max_abs_funding_rate
        volume_min = 0.6
        range_min = 0.0025
        if self.args.strategy_profile == "learning_sampler":
            funding_limit = max(funding_limit, self.args.learning_max_abs_funding_rate)
            volume_min = 0.35
            range_min = 0.001
        funding_ok = abs(funding_rate) <= funding_limit
        volume_ok = features.volume >= avg_volume * volume_min
        range_ok = recent_range_pct >= range_min
        if self.args.strategy_profile == "learning_sampler":
            if signal.side == "buy":
                return (
                    30 <= features.rsi <= 78
                    and funding_ok
                    and volume_ok
                    and range_ok
                    and last_close >= min(features.ema20, features.ema60) * 0.998
                )
            return (
                22 <= features.rsi <= 70
                and funding_ok
                and volume_ok
                and range_ok
                and last_close <= max(features.ema20, features.ema60) * 1.002
            )
        if signal.side == "buy":
            return (
                last_close > features.ema20 > features.ema60
                and 50 <= features.rsi <= 74
                and funding_ok
                and volume_ok
                and range_ok
            )
        return (
            last_close < features.ema20 < features.ema60
            and 26 <= features.rsi <= 50
            and funding_ok
            and volume_ok
            and range_ok
        )

    def _maybe_move_stop_to_break_even(self, managed: ManagedPosition, last_price: float) -> None:
        if not self._is_high_leverage_profile() or managed.stop_moved_to_break_even:
            return
        risk_per_unit = abs(managed.entry_price - managed.stop_loss)
        if risk_per_unit <= 0:
            return
        favorable = (
            last_price - managed.entry_price
            if managed.side == "buy"
            else managed.entry_price - last_price
        )
        if favorable < risk_per_unit * self.args.aggressive_breakeven_r:
            return
        fee_buffer = 0.0003
        if managed.side == "buy":
            managed.stop_loss = max(managed.stop_loss, managed.entry_price * (1 + fee_buffer))
        else:
            managed.stop_loss = min(managed.stop_loss, managed.entry_price * (1 - fee_buffer))
        managed.stop_moved_to_break_even = True
        self.journal.event(
            "stop_moved_to_break_even",
            inst_id=managed.inst_id,
            stop_loss=managed.stop_loss,
            entry_price=managed.entry_price,
            last_price=last_price,
        )

    def _maybe_pyramid(self, managed: ManagedPosition, last_price: float) -> None:
        if not self._is_high_leverage_profile():
            return
        if managed.adds >= self.args.aggressive_max_adds:
            return
        if time.monotonic() - managed.last_add_at < self.args.aggressive_add_cooldown_seconds:
            return
        risk_per_unit = abs(managed.entry_price - managed.stop_loss)
        if risk_per_unit <= 0:
            return
        favorable = (
            last_price - managed.entry_price
            if managed.side == "buy"
            else managed.entry_price - last_price
        )
        trigger = risk_per_unit * self.args.aggressive_pyramid_trigger_r * (managed.adds + 1)
        if favorable < trigger:
            return
        candles = self._fetch_candles(managed.inst_id)
        features = calculate_market_features(candles)
        synthetic_signal = TrendSignal(
            inst_id=managed.inst_id,
            symbol=managed.inst_id.split("-")[0],
            side=managed.side,
            price=last_price,
            reason="aggressive_pyramid",
        )
        if not self._signal_allowed(synthetic_signal, candles, features, self._funding_rate(managed.inst_id)):
            return
        add_size = self._floor_to_step(
            managed.initial_size * self.args.aggressive_pyramid_fraction,
            float(self._instrument_specs(managed.inst_id)["lot_sz"]),
        )
        if add_size <= 0:
            return
        client_order_id = self._client_order_id("ad", managed.inst_id)
        pos_side = self._pos_side_for_order(managed.side)
        try:
            response = self.client.place_order(
                inst_id=managed.inst_id,
                side=managed.side,
                size=self._format_size(add_size),
                order_type="market",
                margin_mode=self.args.margin_mode,
                client_order_id=client_order_id,
                pos_side=pos_side,
            )
        except OKXAPIError as exc:
            managed.last_add_at = time.monotonic()
            self.journal.event(
                "pyramid_order_rejected",
                inst_id=managed.inst_id,
                side=managed.side,
                add_size=add_size,
                reason="okx_rejected_add_order",
                error=str(exc),
            )
            return
        order_id = self._first_data(response).get("ordId", "")
        self.journal.order(
            ts=datetime.now().isoformat(timespec="seconds"),
            action="add_order",
            inst_id=managed.inst_id,
            side=managed.side,
            size=add_size,
            price=last_price,
            status="sent",
            order_id=order_id,
            client_order_id=client_order_id,
            reason="aggressive_pyramid",
        )
        time.sleep(self.args.after_order_sleep_seconds)
        fill_price, fee = self._log_fills(managed.inst_id, order_id)
        add_price = fill_price or last_price
        old_size = managed.size
        managed.entry_price = ((managed.entry_price * old_size) + (add_price * add_size)) / (old_size + add_size)
        managed.size = old_size + add_size
        managed.adds += 1
        managed.last_add_price = add_price
        managed.last_add_at = time.monotonic()
        self.journal.event(
            "position_added",
            inst_id=managed.inst_id,
            add_size=add_size,
            add_price=add_price,
            new_size=managed.size,
            new_entry_price=managed.entry_price,
            fee=fee,
            adds=managed.adds,
        )

    def _pos_side_for_order(self, side: str) -> str | None:
        position_mode = os.getenv("OKX_POSITION_MODE", "").lower()
        if not position_mode and self.args.strategy_profile == "learning_sampler":
            position_mode = "long_short"
        if position_mode != "long_short":
            return None
        return "long" if side == "buy" else "short"

    def _client_order_id(self, prefix: str, inst_id: str) -> str:
        return f"{prefix}{inst_id.replace('-', '').lower()[:8]}{int(time.time() * 1000)}"[:32]

    def _is_high_leverage_profile(self) -> bool:
        return self.args.strategy_profile in {"aggressive_high_leverage", "learning_sampler"}

    def _floor_to_step(self, value: float, step: float) -> float:
        if step <= 0:
            return value
        return int(value / step) * step

    def _format_size(self, value: float) -> str:
        text = f"{value:.8f}".rstrip("0").rstrip(".")
        return text or "0"

    def _clamp(self, value: float, minimum: float, maximum: float) -> float:
        return max(minimum, min(maximum, value))

    def _assert_credentials(self) -> None:
        missing = [
            name
            for name in ["OKX_API_KEY", "OKX_SECRET_KEY", "OKX_PASSPHRASE"]
            if not os.getenv(name, "").strip()
        ]
        if missing:
            raise RuntimeError(f"缺少OKX凭证：{', '.join(missing)}")

    def _assert_demo_mode(self) -> None:
        os.environ["OKX_SIMULATED_TRADING"] = "1"
        self.journal.event("demo_mode_forced", simulated_trading=True)

    def _assert_production_mode(self) -> None:
        if os.getenv("OKX_SIMULATED_TRADING", "1").strip() != "0":
            raise RuntimeError("Production模式要求 OKX_SIMULATED_TRADING=0。")
        if os.getenv("OKX_PRODUCTION_CONFIRM", "").strip() != "YES":
            raise RuntimeError("Production模式要求 OKX_PRODUCTION_CONFIRM=YES。")
        self.journal.event("production_mode_confirmed", simulated_trading=False)

    def _first_data(self, response: dict[str, Any]) -> dict[str, Any]:
        data = response.get("data") or []
        return data[0] if data else {}

    def _to_float(self, value: Any) -> float:
        try:
            if value in (None, ""):
                return 0.0
            return float(value)
        except (TypeError, ValueError):
            return 0.0


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="OKX模拟盘三天自动交易守护进程")
    parser.add_argument("--duration-seconds", type=int, default=3 * 24 * 3600)
    parser.add_argument("--poll-seconds", type=float, default=15)
    parser.add_argument("--bar", default="1m")
    parser.add_argument(
        "--strategy-profile",
        choices=["trend", "aggressive_high_leverage", "learning_sampler"],
        default=os.getenv("OKX_STRATEGY_PROFILE", "trend"),
    )
    parser.add_argument("--leverage", type=int, default=int(os.getenv("OKX_AUTO_LEVERAGE", "20")))
    parser.add_argument("--min-leverage", type=int, default=int(os.getenv("OKX_AGGRESSIVE_MIN_LEVERAGE", "50")))
    parser.add_argument("--max-leverage", type=int, default=int(os.getenv("OKX_AGGRESSIVE_MAX_LEVERAGE", "80")))
    parser.add_argument("--margin-fraction", type=float, default=float(os.getenv("OKX_MARGIN_FRACTION", "0.05")))
    parser.add_argument("--stop-loss-pct", type=float, default=float(os.getenv("OKX_AUTO_STOP_LOSS_PCT", "0.01")))
    parser.add_argument("--take-profit-pct", type=float, default=float(os.getenv("OKX_AUTO_TAKE_PROFIT_PCT", "0.05")))
    parser.add_argument(
        "--aggressive-min-stop-pct",
        type=float,
        default=float(os.getenv("OKX_AGGRESSIVE_MIN_STOP_PCT", "0.0035")),
    )
    parser.add_argument(
        "--aggressive-max-stop-pct",
        type=float,
        default=float(os.getenv("OKX_AGGRESSIVE_MAX_STOP_PCT", "0.0065")),
    )
    parser.add_argument(
        "--aggressive-atr-stop-mult",
        type=float,
        default=float(os.getenv("OKX_AGGRESSIVE_ATR_STOP_MULT", "0.55")),
    )
    parser.add_argument(
        "--aggressive-reward-r",
        type=float,
        default=float(os.getenv("OKX_AGGRESSIVE_REWARD_R", "1.6")),
    )
    parser.add_argument(
        "--aggressive-breakeven-r",
        type=float,
        default=float(os.getenv("OKX_AGGRESSIVE_BREAKEVEN_R", "0.6")),
    )
    parser.add_argument(
        "--aggressive-pyramid-trigger-r",
        type=float,
        default=float(os.getenv("OKX_AGGRESSIVE_PYRAMID_TRIGGER_R", "1.0")),
    )
    parser.add_argument(
        "--aggressive-pyramid-fraction",
        type=float,
        default=float(os.getenv("OKX_AGGRESSIVE_PYRAMID_FRACTION", "0.5")),
    )
    parser.add_argument(
        "--aggressive-max-adds",
        type=int,
        default=int(os.getenv("OKX_AGGRESSIVE_MAX_ADDS", "1")),
    )
    parser.add_argument(
        "--aggressive-add-cooldown-seconds",
        type=float,
        default=float(os.getenv("OKX_AGGRESSIVE_ADD_COOLDOWN_SECONDS", "180")),
    )
    parser.add_argument(
        "--aggressive-max-abs-funding-rate",
        type=float,
        default=float(os.getenv("OKX_AGGRESSIVE_MAX_ABS_FUNDING_RATE", "0.0006")),
    )
    parser.add_argument(
        "--learning-max-abs-funding-rate",
        type=float,
        default=float(os.getenv("OKX_LEARNING_MAX_ABS_FUNDING_RATE", "0.0012")),
    )
    parser.add_argument("--trade-cooldown-seconds", type=float, default=float(os.getenv("OKX_AUTO_TRADE_COOLDOWN_SECONDS", "60")))
    parser.add_argument("--margin-mode", default=os.getenv("OKX_MARGIN_MODE", "isolated"))
    parser.add_argument("--timeout", type=float, default=10)
    parser.add_argument("--max-retries", type=int, default=3)
    parser.add_argument("--retry-delay-seconds", type=float, default=1)
    parser.add_argument("--after-order-sleep-seconds", type=float, default=2)
    parser.add_argument("--error-sleep-seconds", type=float, default=5)
    parser.add_argument("--log-dir", type=Path, default=ROOT / "策略交易日志")
    parser.add_argument(
        "--memory-db",
        type=Path,
        default=Path(os.getenv("OKX_MEMORY_DB", str(ROOT / "策略交易日志" / "trade_memory.db"))),
    )
    parser.set_defaults(simulated_trading=True)
    return parser.parse_args()


def main() -> None:
    load_dotenv(ROOT / ".env")
    args = parse_args()
    trader = OKXDemoAutoTrader(args)

    def stop(_signum: int, _frame: object) -> None:
        trader.stop_requested = True
        trader.journal.event("stop_signal_received")

    signal.signal(signal.SIGINT, stop)
    signal.signal(signal.SIGTERM, stop)
    try:
        trader.run()
    except RuntimeError as exc:
        trader.journal.event("startup_failed", error=str(exc))
        print(f"启动失败：{exc}")
        raise SystemExit(2) from exc


if __name__ == "__main__":
    main()
