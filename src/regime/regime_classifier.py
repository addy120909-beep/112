from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any

from .regime_features import RegimeFeatures, extract_regime_features
from .regime_utils import (
    HIGH_BETA_JUMP_THRESHOLD,
    HIGH_ORDERBOOK_COST_THRESHOLD,
    LIQUIDITY_VOLUME_RATIO_THRESHOLD,
    LOW_VOLATILITY_THRESHOLD,
    MID_VOLATILITY_THRESHOLD,
    RAPID_EMA_SLOPE_THRESHOLD,
    STRONG_TREND_ADX,
    WEAK_TREND_ADX,
    clamp,
)


REGIME_TYPES = {
    "mean_reversion_favorable",
    "trend_favorable",
    "transition_zone",
    "liquidity_thin",
    "noise_dominated",
    "breakout_preparation",
    "unknown",
}

STRATEGY_FAMILIES = {
    "stat_arb",
    "trend",
    "hybrid_mean_reversion",
    "hybrid_trend",
    "trend_shadow",
    "sampling_only",
}


@dataclass(frozen=True)
class RegimeClassification:
    regime_type: str
    regime_confidence: float
    regime_stability: float
    regime_transition_risk: float
    volatility_regime: str
    trend_regime: str
    liquidity_regime: str
    stationarity_regime: str
    correlation_regime: str
    allowed_strategy_families: list[str]
    no_data_leakage_detected: bool = True
    regime_reason: str = ""

    def to_dict(self) -> dict[str, Any]:
        payload = asdict(self)
        payload["allowed_strategy_families"] = ",".join(self.allowed_strategy_families)
        return payload


class RegimeClassifier:
    """Rule-based market regime labeler for V4.0-AC.

    It labels samples from current and historical fields only. Future return
    labels are intentionally outside this class and are used only by reports or
    later fitness evaluation.
    """

    COMPLETENESS_FIELDS = (
        "cointegration_score",
        "p_value",
        "adx",
        "ema_slope",
        "volatility",
        "volume_ratio",
        "beta_jump",
        "correlation",
        "orderbook_cost",
    )

    def classify_row(self, row: dict[str, Any]) -> RegimeClassification:
        try:
            return self.classify(extract_regime_features(row))
        except Exception as exc:  # defensive boundary for streaming mode
            return self._unknown(f"classifier_exception:{type(exc).__name__}")

    def classify(self, features: RegimeFeatures) -> RegimeClassification:
        try:
            volatility_regime = self._volatility_regime(features.volatility)
            trend_regime = self._trend_regime(features.adx, features.ema_slope)
            stationarity_regime = self._stationarity_regime(features.cointegration_score, features.p_value)
            liquidity_regime = self._liquidity_regime(features.volume_ratio, features.orderbook_cost)
            correlation_regime = self._correlation_regime(features.correlation)
            regime_type, reason = self._regime_type(
                features,
                volatility_regime,
                trend_regime,
                stationarity_regime,
                liquidity_regime,
                correlation_regime,
            )
            transition_risk = self._transition_risk(regime_type, volatility_regime)
            stability = self._stability(features, volatility_regime, trend_regime, transition_risk)
            confidence = self._confidence(
                features,
                regime_type,
                volatility_regime,
                trend_regime,
                stationarity_regime,
                correlation_regime,
            )
            return self._classification(
                regime_type,
                confidence,
                stability,
                transition_risk,
                volatility_regime,
                trend_regime,
                liquidity_regime,
                stationarity_regime,
                correlation_regime,
                self._allowed_strategy_families(regime_type),
                reason,
            )
        except Exception as exc:  # defensive boundary for direct feature calls
            return self._unknown(f"classifier_exception:{type(exc).__name__}")

    def _classification(
        self,
        regime_type: str,
        confidence: float,
        stability: float,
        transition_risk: float,
        volatility_regime: str,
        trend_regime: str,
        liquidity_regime: str,
        stationarity_regime: str,
        correlation_regime: str,
        families: list[str],
        reason: str,
    ) -> RegimeClassification:
        normalized_type = regime_type if regime_type in REGIME_TYPES else "unknown"
        normalized_confidence = clamp(confidence)
        if normalized_type == "unknown":
            normalized_confidence = min(normalized_confidence, 0.3)
        allowed = [family for family in families if family in STRATEGY_FAMILIES] or ["sampling_only"]
        return RegimeClassification(
            regime_type=normalized_type,
            regime_confidence=round(normalized_confidence, 4),
            regime_stability=round(clamp(stability), 4),
            regime_transition_risk=round(clamp(transition_risk), 4),
            volatility_regime=volatility_regime,
            trend_regime=trend_regime,
            liquidity_regime=liquidity_regime,
            stationarity_regime=stationarity_regime,
            correlation_regime=correlation_regime,
            allowed_strategy_families=allowed,
            regime_reason=reason,
        )

    def _unknown(self, reason: str) -> RegimeClassification:
        return RegimeClassification(
            regime_type="unknown",
            regime_confidence=0.0,
            regime_stability=0.0,
            regime_transition_risk=1.0,
            volatility_regime="unknown",
            trend_regime="unknown",
            liquidity_regime="unknown",
            stationarity_regime="unknown",
            correlation_regime="unknown",
            allowed_strategy_families=["sampling_only"],
            regime_reason=reason,
        )

    def _volatility_regime(self, volatility: float | None) -> str:
        if volatility is None:
            return "unknown"
        if volatility < LOW_VOLATILITY_THRESHOLD:
            return "low"
        if volatility < MID_VOLATILITY_THRESHOLD:
            return "mid"
        return "high"

    def _trend_regime(self, adx: float | None, ema_slope: float | None) -> str:
        if adx is None or ema_slope is None:
            return "unknown"
        if adx > STRONG_TREND_ADX and ema_slope > 0:
            return "trend_up"
        if adx > STRONG_TREND_ADX and ema_slope < 0:
            return "trend_down"
        if adx > WEAK_TREND_ADX:
            return "weak_trend"
        return "no_trend"

    def _stationarity_regime(self, cointegration_score: float | None, p_value: float | None) -> str:
        if cointegration_score is None:
            return "unknown"
        if cointegration_score > 0.7 and p_value is not None and p_value < 0.1:
            return "strong_stationary"
        if cointegration_score > 0.3:
            return "weak_stationary"
        return "non_stationary"

    def _liquidity_regime(self, volume_ratio: float | None, orderbook_cost: float | None) -> str:
        if volume_ratio is None and orderbook_cost is None:
            return "unknown"
        if orderbook_cost is not None and orderbook_cost > HIGH_ORDERBOOK_COST_THRESHOLD:
            return "thin"
        if volume_ratio is not None and volume_ratio < LIQUIDITY_VOLUME_RATIO_THRESHOLD:
            return "thin"
        return "normal"

    def _correlation_regime(self, correlation: float | None) -> str:
        if correlation is None:
            return "unknown"
        if abs(correlation) > 0.8:
            return "highly_correlated"
        if abs(correlation) > 0.5:
            return "moderately_correlated"
        return "low_correlated"

    def _regime_type(
        self,
        features: RegimeFeatures,
        volatility_regime: str,
        trend_regime: str,
        stationarity_regime: str,
        liquidity_regime: str,
        correlation_regime: str,
    ) -> tuple[str, str]:
        if stationarity_regime == "strong_stationary" and volatility_regime != "high":
            return "mean_reversion_favorable", "strong stationarity with non-high volatility"
        if trend_regime in {"trend_up", "trend_down"} and volatility_regime == "high":
            return "trend_favorable", "strong directional trend with high volatility"
        if volatility_regime == "high" and liquidity_regime == "thin":
            return "liquidity_thin", "high volatility and thin liquidity"
        if trend_regime == "weak_trend" and stationarity_regime == "weak_stationary":
            return "transition_zone", "weak trend and weak stationarity overlap"
        if volatility_regime == "high" and correlation_regime == "low_correlated":
            return "noise_dominated", "high volatility without pair correlation support"
        if self._breakout_preparation(features):
            return "breakout_preparation", "rapid slope or beta jump detected"
        if liquidity_regime == "thin":
            return "liquidity_thin", "thin liquidity fallback for sampling-only coverage"
        if stationarity_regime == "non_stationary" and trend_regime in {"no_trend", "weak_trend", "unknown"}:
            return "noise_dominated", "non-stationary sample without confirmed tradable structure"
        return "unknown", "no rule-based v1 regime matched"

    def _breakout_preparation(self, features: RegimeFeatures) -> bool:
        if features.beta_jump is not None and features.beta_jump > HIGH_BETA_JUMP_THRESHOLD:
            return True
        if features.ema_slope_change is not None and abs(features.ema_slope_change) > RAPID_EMA_SLOPE_THRESHOLD:
            return True
        return features.ema_slope is not None and abs(features.ema_slope) > RAPID_EMA_SLOPE_THRESHOLD

    def _transition_risk(self, regime_type: str, volatility_regime: str) -> float:
        if regime_type in {"transition_zone", "breakout_preparation"}:
            return 0.8
        if volatility_regime == "high":
            return 0.5
        return 0.2

    def _stability(
        self,
        features: RegimeFeatures,
        volatility_regime: str,
        trend_regime: str,
        transition_risk: float,
    ) -> float:
        stability = 1.0 - transition_risk
        if volatility_regime == "high":
            stability -= 0.15
        if trend_regime in {"unknown", "weak_trend"}:
            stability -= 0.1
        if features.beta_jump is not None and features.beta_jump > HIGH_BETA_JUMP_THRESHOLD:
            stability -= 0.2
        return clamp(stability)

    def _confidence(
        self,
        features: RegimeFeatures,
        regime_type: str,
        volatility_regime: str,
        trend_regime: str,
        stationarity_regime: str,
        correlation_regime: str,
    ) -> float:
        stationarity_score = {
            "strong_stationary": 1.0,
            "weak_stationary": 0.55,
            "non_stationary": 0.2,
            "unknown": 0.0,
        }.get(stationarity_regime, 0.0)
        trend_strength_score = {
            "trend_up": 1.0,
            "trend_down": 1.0,
            "weak_trend": 0.55,
            "no_trend": 0.35,
            "unknown": 0.0,
        }.get(trend_regime, 0.0)
        volatility_consistency_score = {
            "low": 0.8,
            "mid": 1.0,
            "high": 0.45,
            "unknown": 0.0,
        }.get(volatility_regime, 0.0)
        correlation_stability_score = {
            "highly_correlated": 1.0,
            "moderately_correlated": 0.65,
            "low_correlated": 0.25,
            "unknown": 0.0,
        }.get(correlation_regime, 0.0)
        data_completeness_score = self._data_completeness(features)
        confidence = (
            stationarity_score * 0.3
            + trend_strength_score * 0.25
            + volatility_consistency_score * 0.2
            + correlation_stability_score * 0.15
            + data_completeness_score * 0.1
        )
        if regime_type == "unknown":
            confidence = min(confidence, 0.3)
        return confidence

    def _data_completeness(self, features: RegimeFeatures) -> float:
        present = sum(1 for field in self.COMPLETENESS_FIELDS if getattr(features, field) is not None)
        return present / len(self.COMPLETENESS_FIELDS)

    def _allowed_strategy_families(self, regime_type: str) -> list[str]:
        return {
            "mean_reversion_favorable": ["stat_arb", "hybrid_mean_reversion"],
            "trend_favorable": ["trend", "hybrid_trend"],
            "liquidity_thin": ["sampling_only"],
            "transition_zone": ["stat_arb", "trend"],
            "noise_dominated": ["sampling_only"],
            "breakout_preparation": ["trend_shadow"],
        }.get(regime_type, ["sampling_only"])
