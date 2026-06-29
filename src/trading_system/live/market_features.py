from __future__ import annotations

from dataclasses import dataclass

from trading_system.shared.market_data import CandleViewData


@dataclass(frozen=True)
class MarketFeatures:
    ema: float = 0.0
    ema20: float = 0.0
    ema60: float = 0.0
    rsi: float = 0.0
    atr: float = 0.0
    volume: float = 0.0


def calculate_market_features(candles: list[CandleViewData]) -> MarketFeatures:
    if not candles:
        return MarketFeatures()
    closes = [candle.close for candle in candles]
    ema20 = ema(closes, 20)
    ema60 = ema(closes, 60)
    return MarketFeatures(
        ema=ema20,
        ema20=ema20,
        ema60=ema60,
        rsi=rsi(closes, 14),
        atr=atr(candles, 14),
        volume=candles[-1].volume,
    )


def ema(values: list[float], period: int) -> float:
    if not values:
        return 0.0
    alpha = 2 / (period + 1)
    current = values[0]
    for value in values[1:]:
        current = alpha * value + (1 - alpha) * current
    return current


def rsi(values: list[float], period: int = 14) -> float:
    if len(values) <= period:
        return 0.0
    gains: list[float] = []
    losses: list[float] = []
    for index in range(1, len(values)):
        change = values[index] - values[index - 1]
        gains.append(max(change, 0.0))
        losses.append(abs(min(change, 0.0)))
    avg_gain = sum(gains[-period:]) / period
    avg_loss = sum(losses[-period:]) / period
    if avg_loss == 0:
        return 100.0
    rs = avg_gain / avg_loss
    return 100 - (100 / (1 + rs))


def atr(candles: list[CandleViewData], period: int = 14) -> float:
    if len(candles) <= 1:
        return 0.0
    true_ranges: list[float] = []
    for index in range(1, len(candles)):
        current = candles[index]
        previous = candles[index - 1]
        true_ranges.append(
            max(
                current.high - current.low,
                abs(current.high - previous.close),
                abs(current.low - previous.close),
            )
        )
    window = true_ranges[-period:]
    return sum(window) / len(window) if window else 0.0
