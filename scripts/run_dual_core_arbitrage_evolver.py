from __future__ import annotations

import argparse
import json
import math
import os
import signal
import sys
import time
from dataclasses import asdict, dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from trading_system.execution.okx_client import OKXAPIError, OKXClient, OKXClientConfig, load_dotenv
from trading_system.live.market_features import MarketFeatures, atr, calculate_market_features, ema
from trading_system.live.trade_journal import TradeJournal
from trading_system.live.trade_memory import TradeMemory
from trading_system.shared.market_data import CandleViewData


BTC = "BTC-USDT-SWAP"
ETH = "ETH-USDT-SWAP"
SYMBOLS = {"BTC": BTC, "ETH": ETH}


@dataclass
class ManagedLeg:
    inst_id: str
    side: str
    size: float
    entry_price: float
    leverage: int
    trade_id: str


@dataclass
class ManagedTrade:
    trade_id: str
    mode: str
    opened_at: str
    z_score: float
    hedge_ratio: float
    legs: list[ManagedLeg]


@dataclass
class EvolverParams:
    entry_z: float = 2.0
    exit_z: float = 0.5
    version: int = 1
    updated_at: str = ""


class DualCoreArbitrageEvolver:
    def __init__(self, args: argparse.Namespace) -> None:
        self.args = args
        self.client = OKXClient(
            config=OKXClientConfig(
                simulated_trading=True,
                timeout=args.timeout,
                max_retries=args.max_retries,
                retry_delay_seconds=args.retry_delay_seconds,
            )
        )
        self.journal = TradeJournal(args.log_dir)
        self.memory = TradeMemory(args.memory_db)
        self.stop_requested = False
        self.instrument_specs: dict[str, dict[str, float | str]] = {}
        self.params = self._load_params()
        self.managed: ManagedTrade | None = self._load_state()
        self.last_hedge_at = datetime.min.replace(tzinfo=UTC)
        self.hedge_ratio = 18.0
        self.last_optimization_date = ""

    def run(self) -> None:
        self._assert_demo_mode()
        started = datetime.now()
        deadline = started + timedelta(seconds=self.args.duration_seconds)
        self.journal.event(
            "dual_core_started",
            strategy="双核套利进化者 v2.0",
            simulated_trading=True,
            started_at=started.isoformat(timespec="seconds"),
            deadline=deadline.isoformat(timespec="seconds"),
            params=asdict(self.params),
        )
        self._write_runtime_state(started, deadline)
        while datetime.now() < deadline and not self.stop_requested:
            try:
                self._maybe_daily_evolve()
                btc_1h = self._fetch_candles(BTC, self.args.signal_bar, self.args.hedge_window)
                eth_1h = self._fetch_candles(ETH, self.args.signal_bar, self.args.hedge_window)
                if len(btc_1h) < 80 or len(eth_1h) < 80:
                    self.journal.event("dual_core_wait_data", btc=len(btc_1h), eth=len(eth_1h))
                    time.sleep(self.args.poll_seconds)
                    continue
                self.hedge_ratio = self._hedge_ratio(btc_1h, eth_1h)
                spread_state = self._spread_state(btc_1h, eth_1h, self.hedge_ratio)
                positions = self._fetch_positions()
                if self.managed or positions:
                    self._manage_existing(spread_state, positions)
                else:
                    opened = self._try_stat_arb(spread_state, btc_1h, eth_1h)
                    if not opened:
                        self._try_trend_enhancement()
                self._write_runtime_state(started, deadline)
                time.sleep(self.args.poll_seconds)
            except KeyboardInterrupt:
                self.stop_requested = True
            except Exception as exc:
                self.journal.event("dual_core_exception", kind=type(exc).__name__, error=str(exc))
                time.sleep(self.args.error_sleep_seconds)
        self._save_state(None)
        self.journal.event("dual_core_stopped", stopped_at=datetime.now().isoformat(timespec="seconds"))

    def _try_stat_arb(
        self,
        spread_state: dict[str, float],
        btc_1h: list[CandleViewData],
        eth_1h: list[CandleViewData],
    ) -> bool:
        z_score = spread_state["z_score"]
        self.journal.event(
            "dual_core_brain",
            mode="stat_arb",
            action="观察价差",
            z_score=z_score,
            entry_z=self.params.entry_z,
            exit_z=self.params.exit_z,
            hedge_ratio=self.hedge_ratio,
            why="等待 Z-Score 超过阈值" if abs(z_score) < self.params.entry_z else "价差偏离触发",
        )
        if abs(z_score) < self.params.entry_z:
            return False
        if z_score > 0:
            legs = [(BTC, "sell"), (ETH, "buy")]
            reason = "z_score_high_short_btc_long_eth"
        else:
            legs = [(BTC, "buy"), (ETH, "sell")]
            reason = "z_score_low_long_btc_short_eth"
        trade_id = self._trade_id("pa")
        managed_legs: list[ManagedLeg] = []
        for inst_id, side in legs:
            candles = btc_1h if inst_id == BTC else eth_1h
            features = calculate_market_features(candles)
            price = candles[-1].close
            leverage = self._adaptive_leverage(price, features.atr)
            self._set_leverage(inst_id, leverage, side)
            size = self._order_size(inst_id, price, leverage, self.args.margin_fraction * 0.70)
            response = self._place_order(inst_id, side, size, trade_id, "stat")
            entry_price = self._ticker_price(inst_id) or price
            leg_trade_id = f"{trade_id}_{inst_id.split('-')[0]}"
            managed_legs.append(
                ManagedLeg(inst_id=inst_id, side=side, size=float(size), entry_price=entry_price, leverage=leverage, trade_id=leg_trade_id)
            )
            stop, take = self._risk_prices(side, entry_price)
            self.memory.open_trade(
                trade_id=leg_trade_id,
                symbol=inst_id,
                direction=side,
                leverage=float(leverage),
                entry_price=entry_price,
                stop_loss_price=stop,
                take_profit_price=take,
                signal_source=f"dual_core_stat_arb:{reason}",
                ema=features.ema,
                ema20=features.ema20,
                ema60=features.ema60,
                rsi=features.rsi,
                atr=features.atr,
                volume=features.volume,
                funding_rate=self._funding_rate(inst_id),
                oi_change=0.0,
                raw_json=json.dumps({"response": response, "z_score": z_score, "hedge_ratio": self.hedge_ratio}, ensure_ascii=False),
            )
        self.managed = ManagedTrade(
            trade_id=trade_id,
            mode="stat_arb",
            opened_at=datetime.now().isoformat(timespec="seconds"),
            z_score=z_score,
            hedge_ratio=self.hedge_ratio,
            legs=managed_legs,
        )
        self._save_state(self.managed)
        self.journal.event("dual_core_position_opened", trade=asdict(self.managed), reason=reason)
        return True

    def _try_trend_enhancement(self) -> bool:
        for symbol, inst_id in SYMBOLS.items():
            candles = self._fetch_candles(inst_id, self.args.signal_bar, 120)
            one_minute = self._fetch_candles(inst_id, self.args.entry_bar, 60)
            if len(candles) < 80 or len(one_minute) < 20:
                continue
            features = calculate_market_features(candles)
            price = one_minute[-1].close
            upper = features.ema20 + 2 * features.atr
            lower = features.ema20 - 2 * features.atr
            side = ""
            if price > upper:
                side = "buy"
            elif price < lower:
                side = "sell"
            self.journal.event(
                "dual_core_brain",
                mode="trend_enhancement",
                symbol=symbol,
                price=price,
                ema20=features.ema20,
                atr=features.atr,
                upper=upper,
                lower=lower,
                action="等待突破" if not side else ("追多" if side == "buy" else "追空"),
            )
            if not side:
                continue
            trade_id = self._trade_id("tr")
            leverage = self._adaptive_leverage(price, features.atr)
            self._set_leverage(inst_id, leverage, side)
            size = self._order_size(inst_id, price, leverage, self.args.margin_fraction * 0.30)
            response = self._place_order(inst_id, side, size, trade_id, "trend")
            entry_price = self._ticker_price(inst_id) or price
            leg_trade_id = f"{trade_id}_{symbol}"
            stop, take = self._risk_prices(side, entry_price)
            self.memory.open_trade(
                trade_id=leg_trade_id,
                symbol=inst_id,
                direction=side,
                leverage=float(leverage),
                entry_price=entry_price,
                stop_loss_price=stop,
                take_profit_price=take,
                signal_source="dual_core_trend_enhancement",
                ema=features.ema,
                ema20=features.ema20,
                ema60=features.ema60,
                rsi=features.rsi,
                atr=features.atr,
                volume=features.volume,
                funding_rate=self._funding_rate(inst_id),
                oi_change=0.0,
                raw_json=json.dumps({"response": response}, ensure_ascii=False),
            )
            self.managed = ManagedTrade(
                trade_id=trade_id,
                mode="trend",
                opened_at=datetime.now().isoformat(timespec="seconds"),
                z_score=0.0,
                hedge_ratio=self.hedge_ratio,
                legs=[ManagedLeg(inst_id, side, float(size), entry_price, leverage, leg_trade_id)],
            )
            self._save_state(self.managed)
            self.journal.event("dual_core_position_opened", trade=asdict(self.managed), reason="trend_enhancement")
            return True
        return False

    def _manage_existing(self, spread_state: dict[str, float], positions: list[dict[str, Any]]) -> None:
        if self.managed is None:
            self.managed = self._managed_from_positions(positions)
            if self.managed:
                self._save_state(self.managed)
        if self.managed is None:
            return
        total_upl = sum(self._to_float(position.get("upl")) for position in positions)
        equity = self._account_equity()
        age_seconds = self._age_seconds(self.managed.opened_at)
        hard_stop_hit = self._hard_stop_hit(positions)
        risk_stop_hit = equity > 0 and total_upl <= -equity * self.args.risk_fraction
        time_stop_hit = age_seconds >= self.args.time_stop_seconds
        stat_exit_hit = self.managed.mode == "stat_arb" and abs(spread_state["z_score"]) <= self.params.exit_z
        reason = ""
        if hard_stop_hit:
            reason = "hard_stop_1_5pct"
        elif risk_stop_hit:
            reason = "portfolio_risk_stop_0_8pct"
        elif time_stop_hit:
            reason = "time_stop_30m"
        elif stat_exit_hit:
            reason = "z_score_mean_reversion"
        self.journal.event(
            "position_heartbeat",
            inst_id="DUAL_CORE",
            positions=[self._position_summary(position) for position in positions],
            position={
                "mode": self.managed.mode,
                "tradeId": self.managed.trade_id,
                "ageSeconds": age_seconds,
                "zScore": spread_state["z_score"],
                "exitZ": self.params.exit_z,
                "upl": total_upl,
                "riskStop": -equity * self.args.risk_fraction if equity else 0,
                "legs": [self._position_summary(position) for position in positions],
            },
        )
        if reason:
            self._close_all_positions(reason)

    def _close_all_positions(self, reason: str) -> None:
        positions = self._fetch_positions()
        for position in positions:
            pos = self._to_float(position.get("pos"))
            if pos == 0:
                continue
            inst_id = str(position.get("instId"))
            pos_side = str(position.get("posSide") or "").lower()
            side = "sell" if pos_side in {"long", "net"} and pos > 0 else "buy"
            response = self.client.place_order(
                inst_id=inst_id,
                side=side,
                size=self._format_size(abs(pos)),
                order_type="market",
                margin_mode=str(position.get("mgnMode") or self.args.margin_mode),
                client_order_id=self._client_order_id("dcclose", inst_id),
                pos_side=pos_side if pos_side in {"long", "short"} else None,
                reduce_only=True,
            )
            exit_price = self._ticker_price(inst_id)
            upl = self._to_float(position.get("upl"))
            self.journal.event("dual_core_position_closed", inst_id=inst_id, reason=reason, response=response, upl=upl)
            if self.managed:
                for leg in self.managed.legs:
                    if leg.inst_id == inst_id:
                        self.memory.close_trade(leg.trade_id, exit_price=exit_price, final_pnl=upl)
        self.managed = None
        self._save_state(None)

    def _maybe_daily_evolve(self) -> None:
        now = datetime.now(UTC)
        today = now.date().isoformat()
        if now.hour != 0 or self.last_optimization_date == today:
            return
        self.last_optimization_date = today
        old = asdict(self.params)
        # Lightweight GA placeholder: mutate around current params using recent outcome direction.
        stats = self._recent_trade_stats()
        if stats["trades"] >= 5 and stats["profit"] < 0:
            self.params.entry_z = min(2.5, self.params.entry_z + 0.1)
            self.params.exit_z = min(0.8, self.params.exit_z + 0.05)
        elif stats["trades"] >= 5 and stats["win_rate"] >= 0.6:
            self.params.entry_z = max(1.5, self.params.entry_z - 0.05)
            self.params.exit_z = max(0.3, self.params.exit_z - 0.03)
        self.params.version += 1
        self.params.updated_at = now.isoformat(timespec="seconds")
        self._save_params()
        self.journal.event("dual_core_params_evolved", old=old, new=asdict(self.params), stats=stats)

    def _recent_trade_stats(self) -> dict[str, float]:
        trades = [trade for trade in self.memory.list_trades() if str(trade.get("signal_source", "")).startswith("dual_core")]
        recent = trades[-100:]
        closed = [trade for trade in recent if trade.get("status") == "closed"]
        wins = [trade for trade in closed if self._to_float(trade.get("final_pnl")) > 0]
        profit = sum(self._to_float(trade.get("final_pnl")) for trade in closed)
        return {
            "trades": float(len(closed)),
            "win_rate": len(wins) / len(closed) if closed else 0.0,
            "profit": profit,
        }

    def _hard_stop_hit(self, positions: list[dict[str, Any]]) -> bool:
        if not self.managed:
            return False
        by_inst = {str(position.get("instId")): position for position in positions}
        for leg in self.managed.legs:
            current = self._to_float((by_inst.get(leg.inst_id) or {}).get("markPx")) or self._ticker_price(leg.inst_id)
            if current <= 0:
                continue
            if leg.side == "buy" and current <= leg.entry_price * (1 - self.args.hard_stop_pct):
                return True
            if leg.side == "sell" and current >= leg.entry_price * (1 + self.args.hard_stop_pct):
                return True
        return False

    def _managed_from_positions(self, positions: list[dict[str, Any]]) -> ManagedTrade | None:
        if not positions:
            return None
        trade_id = self._trade_id("restore")
        legs = []
        for position in positions:
            pos = self._to_float(position.get("pos"))
            if pos == 0:
                continue
            pos_side = str(position.get("posSide") or "long").lower()
            side = "sell" if pos_side == "short" else "buy"
            inst_id = str(position.get("instId"))
            legs.append(
                ManagedLeg(
                    inst_id=inst_id,
                    side=side,
                    size=abs(pos),
                    entry_price=self._to_float(position.get("avgPx") or position.get("openAvgPx")),
                    leverage=int(self._to_float(position.get("lever")) or 20),
                    trade_id=f"{trade_id}_{inst_id.split('-')[0]}",
                )
            )
        if not legs:
            return None
        mode = "stat_arb" if len(legs) >= 2 else "trend"
        return ManagedTrade(trade_id, mode, datetime.now().isoformat(timespec="seconds"), 0.0, self.hedge_ratio, legs)

    def _spread_state(
        self,
        btc: list[CandleViewData],
        eth: list[CandleViewData],
        hedge_ratio: float,
    ) -> dict[str, float]:
        length = min(len(btc), len(eth), self.args.spread_window)
        btc_closes = [c.close for c in btc[-length:]]
        eth_closes = [c.close for c in eth[-length:]]
        spreads = [b - hedge_ratio * e for b, e in zip(btc_closes, eth_closes)]
        mean = sum(spreads) / len(spreads)
        variance = sum((value - mean) ** 2 for value in spreads) / max(1, len(spreads) - 1)
        std = math.sqrt(variance)
        z_score = (spreads[-1] - mean) / std if std > 0 else 0.0
        return {"spread": spreads[-1], "mean": mean, "std": std, "z_score": z_score}

    def _hedge_ratio(self, btc: list[CandleViewData], eth: list[CandleViewData]) -> float:
        now = datetime.now(UTC)
        if (now - self.last_hedge_at).total_seconds() < self.args.hedge_refresh_seconds and self.hedge_ratio > 0:
            return self.hedge_ratio
        length = min(len(btc), len(eth), self.args.hedge_window)
        x = [c.close for c in eth[-length:]]
        y = [c.close for c in btc[-length:]]
        x_mean = sum(x) / len(x)
        y_mean = sum(y) / len(y)
        var_x = sum((value - x_mean) ** 2 for value in x)
        cov_xy = sum((xv - x_mean) * (yv - y_mean) for xv, yv in zip(x, y))
        beta = cov_xy / var_x if var_x else self.hedge_ratio
        beta = max(1.0, min(80.0, beta))
        self.last_hedge_at = now
        self.journal.event("dual_core_hedge_updated", hedge_ratio=beta, samples=length)
        return beta

    def _adaptive_leverage(self, price: float, atr_value: float) -> int:
        atr_pct_percent = (atr_value / price * 100) if price else 1.0
        leverage = 50 / max(atr_pct_percent, 0.01)
        return int(max(self.args.min_leverage, min(self.args.max_leverage, leverage)))

    def _order_size(self, inst_id: str, price: float, leverage: int, margin_fraction: float) -> str:
        equity = self._account_equity()
        target_notional = equity * margin_fraction * leverage
        contract_notional = self._contract_notional(self._instrument_specs(inst_id), price)
        raw = target_notional / contract_notional if contract_notional else 0.0
        specs = self._instrument_specs(inst_id)
        size = self._floor_to_step(raw, float(specs["lot_sz"]))
        size = max(size, float(specs["min_sz"]))
        return self._format_size(size)

    def _set_leverage(self, inst_id: str, leverage: int, side: str) -> None:
        pos_side = self._pos_side(side)
        try:
            self.client.set_leverage(inst_id=inst_id, leverage=str(leverage), margin_mode=self.args.margin_mode, pos_side=pos_side)
            self.journal.event("dual_core_leverage_set", inst_id=inst_id, leverage=leverage, pos_side=pos_side)
        except OKXAPIError as exc:
            fallback = max(self.args.min_leverage, min(20, leverage))
            self.client.set_leverage(inst_id=inst_id, leverage=str(fallback), margin_mode=self.args.margin_mode, pos_side=pos_side)
            self.journal.event("dual_core_leverage_fallback", inst_id=inst_id, selected=leverage, effective=fallback, error=str(exc))

    def _place_order(self, inst_id: str, side: str, size: str, trade_id: str, prefix: str) -> dict[str, Any]:
        response = self.client.place_order(
            inst_id=inst_id,
            side=side,
            size=size,
            order_type="market",
            margin_mode=self.args.margin_mode,
            client_order_id=self._client_order_id(prefix, inst_id),
            pos_side=self._pos_side(side),
        )
        self.journal.event("dual_core_order_sent", inst_id=inst_id, side=side, size=size, trade_id=trade_id, response=response)
        return response

    def _fetch_candles(self, inst_id: str, bar: str, limit: int) -> list[CandleViewData]:
        rows = list(reversed(self.client.get_candles(inst_id=inst_id, bar=bar, limit=limit).get("data") or []))
        return [
            CandleViewData(
                timestamp=str(row[0]),
                open=float(row[1]),
                high=float(row[2]),
                low=float(row[3]),
                close=float(row[4]),
                volume=float(row[5]),
            )
            for row in rows
        ]

    def _fetch_positions(self) -> list[dict[str, Any]]:
        rows = self.client.get_positions(inst_type="SWAP").get("data") or []
        return [row for row in rows if self._to_float(row.get("pos")) != 0]

    def _account_equity(self) -> float:
        data = ((self.client.get_balance("USDT").get("data") or [{}])[0]) or {}
        total = self._to_float(data.get("totalEq"))
        if total:
            return total
        details = data.get("details") or []
        usdt = next((item for item in details if item.get("ccy") == "USDT"), {})
        return self._to_float(usdt.get("availEq") or usdt.get("availBal"))

    def _ticker_price(self, inst_id: str) -> float:
        data = ((self.client.get_ticker(inst_id).get("data") or [{}])[0]) or {}
        return self._to_float(data.get("last"))

    def _funding_rate(self, inst_id: str) -> float:
        try:
            data = ((self.client.get_funding_rate(inst_id).get("data") or [{}])[0]) or {}
            return self._to_float(data.get("fundingRate"))
        except Exception:
            return 0.0

    def _instrument_specs(self, inst_id: str) -> dict[str, float | str]:
        if inst_id in self.instrument_specs:
            return self.instrument_specs[inst_id]
        data = ((self.client.get_instrument(inst_id).get("data") or [{}])[0]) or {}
        specs: dict[str, float | str] = {
            "ct_val": self._to_float(data.get("ctVal")) or 1.0,
            "lot_sz": self._to_float(data.get("lotSz")) or 1.0,
            "min_sz": self._to_float(data.get("minSz") or data.get("lotSz")) or 1.0,
            "ct_val_ccy": str(data.get("ctValCcy") or ""),
        }
        self.instrument_specs[inst_id] = specs
        return specs

    def _contract_notional(self, specs: dict[str, float | str], price: float) -> float:
        ct_val = float(specs["ct_val"])
        if str(specs.get("ct_val_ccy") or "").upper() in {"USDT", "USD"}:
            return ct_val
        return price * ct_val

    def _risk_prices(self, side: str, entry: float) -> tuple[float, float]:
        if side == "buy":
            return entry * (1 - self.args.hard_stop_pct), entry * (1 + self.args.hard_stop_pct * 2)
        return entry * (1 + self.args.hard_stop_pct), entry * (1 - self.args.hard_stop_pct * 2)

    def _position_summary(self, position: dict[str, Any]) -> dict[str, Any]:
        return {key: position.get(key) for key in ["instId", "posSide", "pos", "lever", "avgPx", "markPx", "upl", "uplRatio", "liqPx"]}

    def _pos_side(self, side: str) -> str:
        return "long" if side == "buy" else "short"

    def _client_order_id(self, prefix: str, inst_id: str) -> str:
        return f"{prefix}{inst_id.replace('-', '').lower()[:8]}{int(time.time() * 1000)}"[:32]

    def _trade_id(self, prefix: str) -> str:
        return f"{prefix}{int(time.time() * 1000)}"

    def _floor_to_step(self, value: float, step: float) -> float:
        if step <= 0:
            return value
        return int(value / step) * step

    def _format_size(self, value: float) -> str:
        return f"{value:.8f}".rstrip("0").rstrip(".")

    def _to_float(self, value: Any) -> float:
        try:
            if value in (None, ""):
                return 0.0
            return float(value)
        except (TypeError, ValueError):
            return 0.0

    def _age_seconds(self, opened_at: str) -> float:
        try:
            return max(0.0, (datetime.now() - datetime.fromisoformat(opened_at)).total_seconds())
        except ValueError:
            return 0.0

    def _assert_demo_mode(self) -> None:
        if os.getenv("OKX_SIMULATED_TRADING", "1").strip() == "0":
            raise OKXAPIError("Dual Core Evolver is locked to OKX simulated trading.")
        self.journal.event("dual_core_demo_mode_forced", simulated_trading=True)

    def _load_params(self) -> EvolverParams:
        if self.args.params_path.exists():
            try:
                payload = json.loads(self.args.params_path.read_text(encoding="utf-8"))
                return EvolverParams(**{**asdict(EvolverParams()), **payload})
            except Exception:
                pass
        params = EvolverParams(updated_at=datetime.now(UTC).isoformat(timespec="seconds"))
        return params

    def _save_params(self) -> None:
        self.args.params_path.parent.mkdir(parents=True, exist_ok=True)
        self.args.params_path.write_text(json.dumps(asdict(self.params), ensure_ascii=False, indent=2), encoding="utf-8")

    def _load_state(self) -> ManagedTrade | None:
        if not self.args.state_path.exists():
            return None
        try:
            payload = json.loads(self.args.state_path.read_text(encoding="utf-8"))
            if not payload:
                return None
            legs = [ManagedLeg(**item) for item in payload.get("legs", [])]
            return ManagedTrade(
                trade_id=payload["trade_id"],
                mode=payload["mode"],
                opened_at=payload["opened_at"],
                z_score=float(payload.get("z_score", 0.0)),
                hedge_ratio=float(payload.get("hedge_ratio", 0.0)),
                legs=legs,
            )
        except Exception:
            return None

    def _save_state(self, state: ManagedTrade | None) -> None:
        self.args.state_path.parent.mkdir(parents=True, exist_ok=True)
        payload = asdict(state) if state else {}
        self.args.state_path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")

    def _write_runtime_state(self, started: datetime, deadline: datetime) -> None:
        path = ROOT / "runtime" / "strategy_runtime_state.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            json.dumps(
                {
                    "updated_at": datetime.now().isoformat(timespec="seconds"),
                    "started_at": started.isoformat(timespec="seconds"),
                    "deadline_at": deadline.isoformat(timespec="seconds"),
                    "strategy_profile": "dual_core_arbitrage_evolver_v2",
                    "simulated_trading": True,
                    "symbols": [BTC, ETH],
                    "params": asdict(self.params),
                    "managed_trade": asdict(self.managed) if self.managed else None,
                },
                ensure_ascii=False,
                indent=2,
            ),
            encoding="utf-8",
        )


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run Dual Core Arbitrage Evolver on OKX demo trading.")
    parser.add_argument("--duration-seconds", type=int, default=172800)
    parser.add_argument("--poll-seconds", type=float, default=10)
    parser.add_argument("--signal-bar", default="1H")
    parser.add_argument("--entry-bar", default="1m")
    parser.add_argument("--hedge-window", type=int, default=200)
    parser.add_argument("--spread-window", type=int, default=160)
    parser.add_argument("--hedge-refresh-seconds", type=float, default=21600)
    parser.add_argument("--min-leverage", type=int, default=20)
    parser.add_argument("--max-leverage", type=int, default=80)
    parser.add_argument("--margin-fraction", type=float, default=0.003)
    parser.add_argument("--risk-fraction", type=float, default=0.008)
    parser.add_argument("--hard-stop-pct", type=float, default=0.015)
    parser.add_argument("--time-stop-seconds", type=float, default=1800)
    parser.add_argument("--margin-mode", default=os.getenv("OKX_MARGIN_MODE", "isolated"))
    parser.add_argument("--timeout", type=float, default=6)
    parser.add_argument("--max-retries", type=int, default=1)
    parser.add_argument("--retry-delay-seconds", type=float, default=0.5)
    parser.add_argument("--error-sleep-seconds", type=float, default=5)
    parser.add_argument("--log-dir", type=Path, default=ROOT / "策略交易日志")
    parser.add_argument("--memory-db", type=Path, default=ROOT / "策略交易日志" / "trade_memory.db")
    parser.add_argument("--state-path", type=Path, default=ROOT / "runtime" / "dual_core_arbitrage_state.json")
    parser.add_argument("--params-path", type=Path, default=ROOT / "runtime" / "dual_core_params.json")
    return parser.parse_args()


def main() -> None:
    load_dotenv(ROOT / ".env")
    os.environ["OKX_SIMULATED_TRADING"] = "1"
    os.environ.setdefault("OKX_POSITION_MODE", "long_short")
    args = parse_args()
    runner = DualCoreArbitrageEvolver(args)

    def stop(_signum: int, _frame: Any) -> None:
        runner.stop_requested = True
        runner.journal.event("dual_core_stop_signal_received")

    signal.signal(signal.SIGINT, stop)
    signal.signal(signal.SIGTERM, stop)
    runner.run()


if __name__ == "__main__":
    main()
