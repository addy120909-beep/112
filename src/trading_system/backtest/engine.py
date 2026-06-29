from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import pandas as pd

from trading_system.backtest.metrics import summarize_performance
from trading_system.backtest.models import BacktestResult, Position, Signal, Trade
from trading_system.backtest.strategy import Strategy


@dataclass(frozen=True)
class BacktestConfig:
    symbol: str
    initial_equity: float = 10_000.0
    leverage: float = 15.0
    taker_fee_rate: float = 0.0005
    maker_fee_rate: float = 0.0002
    use_taker_fee: bool = True
    slippage_bps: float = 2.0
    maintenance_margin_rate: float = 0.005
    risk_fraction: float = 0.01
    max_risk_fraction: float = 0.02
    max_margin_fraction: float = 0.95
    allow_long: bool = True
    allow_short: bool = True
    conservative_stop_ordering: bool = True
    liquidation_first_ordering: bool = True


class BacktestEngine:
    def __init__(self, config: BacktestConfig, strategy: Strategy) -> None:
        self.config = config
        self.strategy = strategy

    def run(
        self,
        candles: pd.DataFrame,
        parameters: dict[str, Any] | None = None,
    ) -> BacktestResult:
        data = self.strategy.prepare_data(candles).reset_index(drop=True)
        self._validate_data(data)

        balance = self.config.initial_equity
        position: Position | None = None
        position_entry_index = 0
        trades: list[Trade] = []
        equity_rows: list[dict[str, Any]] = []

        start_index = max(self.strategy.warmup_bars, 1)
        for index in range(start_index, len(data)):
            row = data.iloc[index]

            if position is not None:
                stop_trade = self._maybe_close_intrabar(
                    position=position,
                    row=row,
                    balance=balance,
                    entry_index=position_entry_index,
                    current_index=index,
                )
                if stop_trade is not None:
                    balance += self._close_cashflow(stop_trade)
                    trades.append(stop_trade)
                    position = None

            if position is not None:
                funding_pnl = self._apply_funding(position, row)
                balance += funding_pnl
                position.funding_pnl += funding_pnl

            mark_equity = balance
            if position is not None:
                mark_equity += position.unrealized_pnl(float(row["close"]))
            equity_rows.append(
                {
                    "datetime": row["datetime"],
                    "equity": mark_equity,
                    "balance": balance,
                    "close": float(row["close"]),
                    "position_side": position.side if position else "",
                    "position_qty": position.qty if position else 0.0,
                }
            )

            if index >= len(data) - 1:
                continue

            signal = self.strategy.on_bar(data, index, position)
            next_row = data.iloc[index + 1]

            if position is None:
                opened = self._maybe_open_position(signal, next_row, balance)
                if opened is not None:
                    position, entry_fee = opened
                    balance -= entry_fee
                    position_entry_index = index + 1
                continue

            if signal.action == "exit":
                exit_price = self._market_price(
                    price=float(next_row["open"]),
                    side=position.side,
                    is_entry=False,
                )
                trade = self._close_position(
                    position=position,
                    exit_time=next_row["datetime"],
                    exit_price=exit_price,
                    reason=signal.reason or "signal_exit",
                    entry_index=position_entry_index,
                    exit_index=index + 1,
                )
                balance += self._close_cashflow(trade)
                trades.append(trade)
                position = None

        if position is not None:
            final_row = data.iloc[-1]
            exit_price = self._market_price(
                price=float(final_row["close"]),
                side=position.side,
                is_entry=False,
            )
            trade = self._close_position(
                position=position,
                exit_time=final_row["datetime"],
                exit_price=exit_price,
                reason="end_of_data",
                entry_index=position_entry_index,
                exit_index=len(data) - 1,
            )
            balance += self._close_cashflow(trade)
            trades.append(trade)

        equity_curve = pd.DataFrame(equity_rows)
        if equity_curve.empty:
            equity_curve = pd.DataFrame(
                [
                    {
                        "datetime": data.iloc[-1]["datetime"],
                        "equity": balance,
                        "balance": balance,
                        "close": float(data.iloc[-1]["close"]),
                        "position_side": "",
                        "position_qty": 0.0,
                    }
                ]
            )
        final_equity = float(balance)
        metrics = summarize_performance(
            initial_equity=self.config.initial_equity,
            final_equity=final_equity,
            equity_curve=equity_curve,
            trades=trades,
        )
        return BacktestResult(
            symbol=self.config.symbol,
            initial_equity=self.config.initial_equity,
            final_equity=final_equity,
            trades=trades,
            equity_curve=equity_curve,
            metrics=metrics,
            parameters=parameters or {},
        )

    def _validate_data(self, data: pd.DataFrame) -> None:
        required = ["datetime", "open", "high", "low", "close", "volume", "funding_rate"]
        missing = [column for column in required if column not in data.columns]
        if missing:
            raise ValueError(f"Backtest data missing columns: {missing}")
        if len(data) < self.strategy.warmup_bars + 2:
            raise ValueError("Not enough candles for the configured strategy warmup.")

    def _maybe_open_position(
        self,
        signal: Signal,
        row: pd.Series,
        equity: float,
    ) -> tuple[Position, float] | None:
        if signal.action not in ("enter_long", "enter_short"):
            return None
        side = "long" if signal.action == "enter_long" else "short"
        if side == "long" and not self.config.allow_long:
            return None
        if side == "short" and not self.config.allow_short:
            return None
        if signal.stop_loss is None:
            return None

        leverage = min(float(signal.leverage or self.config.leverage), self.config.leverage)
        risk_fraction = min(
            float(signal.risk_fraction or self.config.risk_fraction),
            self.config.max_risk_fraction,
        )
        entry_price = self._market_price(float(row["open"]), side=side, is_entry=True)
        stop_distance = abs(entry_price - float(signal.stop_loss)) / entry_price
        if stop_distance <= 0:
            return None

        risk_notional = equity * risk_fraction / stop_distance
        max_notional = equity * leverage * self.config.max_margin_fraction
        notional = min(risk_notional, max_notional)
        if notional <= 0:
            return None

        qty = notional / entry_price
        fee = notional * self._fee_rate()
        if fee >= equity:
            return None

        position = Position(
            symbol=self.config.symbol,
            side=side,
            qty=qty,
            entry_price=entry_price,
            leverage=leverage,
            entry_time=row["datetime"],
            stop_loss=float(signal.stop_loss),
            take_profit=signal.take_profit,
            entry_fee=fee,
        )
        return position, fee

    def _maybe_close_intrabar(
        self,
        position: Position,
        row: pd.Series,
        balance: float,
        entry_index: int,
        current_index: int,
    ) -> Trade | None:
        liquidation_price = self._liquidation_price(position)
        if position.side == "long":
            hit_liquidation = float(row["low"]) <= liquidation_price
            hit_stop = position.stop_loss is not None and float(row["low"]) <= position.stop_loss
            hit_take = position.take_profit is not None and float(row["high"]) >= position.take_profit
        else:
            hit_liquidation = float(row["high"]) >= liquidation_price
            hit_stop = position.stop_loss is not None and float(row["high"]) >= position.stop_loss
            hit_take = position.take_profit is not None and float(row["low"]) <= position.take_profit

        if hit_liquidation and self.config.liquidation_first_ordering:
            return self._close_position(
                position=position,
                exit_time=row["datetime"],
                exit_price=liquidation_price,
                reason="liquidation",
                entry_index=entry_index,
                exit_index=current_index,
            )

        if self.config.conservative_stop_ordering and hit_stop:
            stop_price = self._market_price(float(position.stop_loss), position.side, False)
            return self._close_position(
                position=position,
                exit_time=row["datetime"],
                exit_price=stop_price,
                reason="stop_loss",
                entry_index=entry_index,
                exit_index=current_index,
            )

        if hit_take:
            take_price = self._market_price(float(position.take_profit), position.side, False)
            return self._close_position(
                position=position,
                exit_time=row["datetime"],
                exit_price=take_price,
                reason="take_profit",
                entry_index=entry_index,
                exit_index=current_index,
            )

        if hit_stop:
            stop_price = self._market_price(float(position.stop_loss), position.side, False)
            return self._close_position(
                position=position,
                exit_time=row["datetime"],
                exit_price=stop_price,
                reason="stop_loss",
                entry_index=entry_index,
                exit_index=current_index,
            )

        if hit_liquidation:
            return self._close_position(
                position=position,
                exit_time=row["datetime"],
                exit_price=liquidation_price,
                reason="liquidation",
                entry_index=entry_index,
                exit_index=current_index,
            )

        if balance <= 0:
            return self._close_position(
                position=position,
                exit_time=row["datetime"],
                exit_price=float(row["close"]),
                reason="account_equity_depleted",
                entry_index=entry_index,
                exit_index=current_index,
            )

        return None

    def _close_position(
        self,
        position: Position,
        exit_time: pd.Timestamp,
        exit_price: float,
        reason: str,
        entry_index: int,
        exit_index: int,
    ) -> Trade:
        gross_pnl = position.unrealized_pnl(exit_price)
        exit_fee = abs(position.qty * exit_price) * self._fee_rate()
        fees = position.entry_fee + exit_fee
        net_pnl = gross_pnl + position.funding_pnl - fees
        margin = position.initial_margin
        return_pct_on_margin = net_pnl / margin if margin > 0 else 0.0
        return Trade(
            symbol=position.symbol,
            side=position.side,
            entry_time=position.entry_time,
            exit_time=exit_time,
            entry_price=position.entry_price,
            exit_price=exit_price,
            qty=position.qty,
            leverage=position.leverage,
            gross_pnl=gross_pnl,
            entry_fee=position.entry_fee,
            exit_fee=exit_fee,
            fees=fees,
            funding_pnl=position.funding_pnl,
            net_pnl=net_pnl,
            return_pct_on_margin=return_pct_on_margin,
            reason=reason,
            bars_held=max(exit_index - entry_index, 0),
        )

    def _close_cashflow(self, trade: Trade) -> float:
        # Entry fees and funding are booked while the position is open.
        return trade.gross_pnl - trade.exit_fee

    def _apply_funding(self, position: Position, row: pd.Series) -> float:
        funding_rate = float(row.get("funding_rate", 0.0) or 0.0)
        if funding_rate == 0.0:
            return 0.0
        notional = abs(position.qty * float(row["close"]))
        return -position.direction * notional * funding_rate

    def _liquidation_price(self, position: Position) -> float:
        if position.side == "long":
            return position.entry_price * (
                1.0 - 1.0 / position.leverage + self.config.maintenance_margin_rate
            )
        return position.entry_price * (
            1.0 + 1.0 / position.leverage - self.config.maintenance_margin_rate
        )

    def _market_price(self, price: float, side: str, is_entry: bool) -> float:
        slippage = self.config.slippage_bps / 10_000
        is_buy = (side == "long" and is_entry) or (side == "short" and not is_entry)
        return price * (1.0 + slippage) if is_buy else price * (1.0 - slippage)

    def _fee_rate(self) -> float:
        return self.config.taker_fee_rate if self.config.use_taker_fee else self.config.maker_fee_rate
