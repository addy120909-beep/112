from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from trading_system.backtest.indicators import atr, donchian_high, donchian_low, ema
from trading_system.backtest.models import Position, Signal


class Strategy:
    warmup_bars: int = 0

    def prepare_data(self, candles: pd.DataFrame) -> pd.DataFrame:
        return candles

    def on_bar(
        self,
        data: pd.DataFrame,
        index: int,
        position: Position | None,
    ) -> Signal:
        raise NotImplementedError


@dataclass(frozen=True)
class DonchianBreakoutParams:
    entry_period: int = 55
    exit_period: int = 20
    trend_ema_period: int = 200
    atr_period: int = 14
    atr_stop_multiple: float = 2.0
    risk_fraction: float = 0.01
    leverage: float = 15.0
    volume_period: int = 20
    require_volume_filter: bool = True


class DonchianBreakoutStrategy(Strategy):
    """Multi-period Donchian breakout strategy for OKX perpetual futures."""

    def __init__(self, params: DonchianBreakoutParams | None = None) -> None:
        self.params = params or DonchianBreakoutParams()
        self.warmup_bars = max(
            self.params.entry_period,
            self.params.exit_period,
            self.params.trend_ema_period,
            self.params.atr_period,
            self.params.volume_period,
        ) + 2

    def prepare_data(self, candles: pd.DataFrame) -> pd.DataFrame:
        p = self.params
        data = candles.copy()
        data["trend_ema"] = ema(data["close"], p.trend_ema_period)
        data["atr"] = atr(data, p.atr_period)
        data["donchian_entry_high"] = donchian_high(data, p.entry_period).shift(1)
        data["donchian_entry_low"] = donchian_low(data, p.entry_period).shift(1)
        data["donchian_exit_high"] = donchian_high(data, p.exit_period).shift(1)
        data["donchian_exit_low"] = donchian_low(data, p.exit_period).shift(1)
        data["volume_ma"] = data["volume"].rolling(
            window=p.volume_period,
            min_periods=p.volume_period,
        ).mean()
        return data

    def on_bar(
        self,
        data: pd.DataFrame,
        index: int,
        position: Position | None,
    ) -> Signal:
        row = data.iloc[index]
        p = self.params
        if pd.isna(row["atr"]) or pd.isna(row["trend_ema"]):
            return Signal()

        close = float(row["close"])
        atr_value = float(row["atr"])
        volume_ok = True
        if p.require_volume_filter:
            volume_ok = float(row["volume"]) >= float(row["volume_ma"])

        if position:
            if position.side == "long" and close < float(row["donchian_exit_low"]):
                return Signal(action="exit", reason="donchian_exit_long")
            if position.side == "short" and close > float(row["donchian_exit_high"]):
                return Signal(action="exit", reason="donchian_exit_short")
            return Signal()

        breakout_high = float(row["donchian_entry_high"])
        breakout_low = float(row["donchian_entry_low"])

        if close > breakout_high and close > float(row["trend_ema"]) and volume_ok:
            stop_loss = close - p.atr_stop_multiple * atr_value
            return Signal(
                action="enter_long",
                reason="donchian_breakout_long",
                stop_loss=stop_loss,
                risk_fraction=p.risk_fraction,
                leverage=p.leverage,
            )

        if close < breakout_low and close < float(row["trend_ema"]) and volume_ok:
            stop_loss = close + p.atr_stop_multiple * atr_value
            return Signal(
                action="enter_short",
                reason="donchian_breakout_short",
                stop_loss=stop_loss,
                risk_fraction=p.risk_fraction,
                leverage=p.leverage,
            )

        return Signal()

