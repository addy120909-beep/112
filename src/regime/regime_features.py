from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from .regime_utils import safe_float


LEAKAGE_FIELD_PREFIXES = (
    "future_return_",
    "future_spread_return_",
)
LEAKAGE_FIELDS = {
    "max_favorable_excursion_1h",
    "max_adverse_excursion_1h",
    "max_favorable_excursion_4h",
    "max_adverse_excursion_4h",
    "mfe",
    "mae",
}


@dataclass(frozen=True)
class RegimeFeatures:
    timestamp: str = ""
    symbol: str = ""
    cointegration_score: float | None = None
    p_value: float | None = None
    zscore: float | None = None
    adx: float | None = None
    ema_slope: float | None = None
    volume_ratio: float | None = None
    volatility: float | None = None
    hurst: float | None = None
    half_life: float | None = None
    beta_jump: float | None = None
    correlation: float | None = None
    orderbook_cost: float | None = None
    ema_slope_change: float | None = None


def extract_regime_features(row: dict[str, Any]) -> RegimeFeatures:
    """Build regime features without reading any future-label columns."""

    return RegimeFeatures(
        timestamp=str(row.get("timestamp") or ""),
        symbol=str(row.get("symbol") or ""),
        cointegration_score=safe_float(row.get("cointegration_score")),
        p_value=safe_float(row.get("p_value")),
        zscore=safe_float(row.get("zscore")),
        adx=safe_float(row.get("adx")),
        ema_slope=safe_float(row.get("ema_slope")),
        volume_ratio=safe_float(row.get("volume_ratio")),
        volatility=safe_float(row.get("volatility")),
        hurst=safe_float(row.get("hurst")),
        half_life=safe_float(row.get("half_life") or row.get("half_life_hours")),
        beta_jump=safe_float(row.get("beta_jump")),
        correlation=safe_float(row.get("correlation") or row.get("corr")),
        orderbook_cost=safe_float(row.get("orderbook_cost") or row.get("expected_cost_pct")),
        ema_slope_change=safe_float(row.get("ema_slope_change")),
    )


def has_leakage_fields(row: dict[str, Any]) -> bool:
    for key, value in row.items():
        if value in (None, ""):
            continue
        if key in LEAKAGE_FIELDS or any(key.startswith(prefix) for prefix in LEAKAGE_FIELD_PREFIXES):
            return True
    return False
