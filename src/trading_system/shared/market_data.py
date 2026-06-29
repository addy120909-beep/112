from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class CandleViewData:
    """A normalized OHLCV candle shared by strategies and read-only observers."""

    timestamp: str
    open: float
    high: float
    low: float
    close: float
    volume: float

