from __future__ import annotations

from collections import Counter
from typing import Any, Iterable


LOW_VOLATILITY_THRESHOLD = 0.008
MID_VOLATILITY_THRESHOLD = 0.018
WEAK_TREND_ADX = 15.0
STRONG_TREND_ADX = 25.0
LIQUIDITY_VOLUME_RATIO_THRESHOLD = 0.6
HIGH_ORDERBOOK_COST_THRESHOLD = 0.003
HIGH_BETA_JUMP_THRESHOLD = 0.18
RAPID_EMA_SLOPE_THRESHOLD = 0.01


def clamp(value: float, lower: float = 0.0, upper: float = 1.0) -> float:
    return max(lower, min(upper, value))


def safe_float(value: Any) -> float | None:
    try:
        if value in (None, ""):
            return None
        return float(value)
    except (TypeError, ValueError):
        return None


def has_float(value: Any) -> bool:
    return safe_float(value) is not None


def mean(values: Iterable[float]) -> float:
    values = list(values)
    if not values:
        return 0.0
    return sum(values) / len(values)


def distribution(values: Iterable[Any]) -> dict[str, int]:
    return dict(Counter(str(value or "unknown") for value in values))


def risk_bucket(value: Any) -> str:
    risk = safe_float(value)
    if risk is None:
        return "unknown"
    if risk >= 0.7:
        return "high"
    if risk >= 0.4:
        return "medium"
    return "low"
