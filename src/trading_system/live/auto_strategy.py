from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from trading_system.shared.market_data import CandleViewData


SignalSide = Literal["buy", "sell"]


@dataclass(frozen=True)
class TrendSignal:
    inst_id: str
    symbol: str
    side: SignalSide
    price: float
    reason: str


def detect_trend_signal(
    symbol: str,
    inst_id: str,
    candles: list[CandleViewData],
    min_bars: int = 70,
) -> TrendSignal | None:
    if len(candles) < min_bars:
        return None

    closes = [candle.close for candle in candles]
    highs = [candle.high for candle in candles]
    lows = [candle.low for candle in candles]
    last_close = closes[-1]
    ema20 = ema(closes, 20)
    ema60 = ema(closes, 60)
    previous_high = max(highs[-21:-1])
    previous_low = min(lows[-21:-1])
    recent_range_pct = (max(highs[-20:]) - min(lows[-20:])) / last_close * 100

    if recent_range_pct < 0.25:
        return None

    if last_close > ema20 > ema60 and last_close >= previous_high:
        return TrendSignal(
            inst_id=inst_id,
            symbol=symbol,
            side="buy",
            price=last_close,
            reason="ema20_above_ema60_breakout",
        )
    if last_close < ema20 < ema60 and last_close <= previous_low:
        return TrendSignal(
            inst_id=inst_id,
            symbol=symbol,
            side="sell",
            price=last_close,
            reason="ema20_below_ema60_breakdown",
        )
    return None


def ema(values: list[float], period: int) -> float:
    alpha = 2 / (period + 1)
    current = values[0]
    for value in values[1:]:
        current = alpha * value + (1 - alpha) * current
    return current

