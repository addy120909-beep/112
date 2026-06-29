from __future__ import annotations

import csv
import hashlib
import json
from dataclasses import asdict, dataclass
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from typing import Any


COINTEGRATION_SCORE_PVALUE_CAP = 0.2
TRADE_ENGINE_SCORE_THRESHOLD = 0.7
SHADOW_SCORE_THRESHOLD = 0.3
TREND_DETECTION_ADX = 15.0
DAILY_SAMPLE_BUDGET = 200
DEFAULT_DEDUP_WINDOW_SECONDS = 300
DEFAULT_MAX_SAMPLES_PER_BUCKET_PER_HOUR = 10

BLOCK_REASON_KEYS = [
    "cointegration_filter_failed",
    "cointegration_score_not_trade_grade",
    "z_not_extreme",
    "edge_less_than_cost",
    "api_cooldown",
    "loss_soft_stop",
    "daily_loss_soft_stop",
    "consecutive_loss_soft_stop",
    "beta_jump",
    "hurst_failed",
    "half_life_failed",
    "adf_failed",
    "orderbook_cost_too_high",
    "trend_not_confirmed",
    "volume_not_confirmed",
    "breakout_not_confirmed",
]

BLOCK_REASON_PRIORITY = {
    key: index for index, key in enumerate(BLOCK_REASON_KEYS)
}


def cointegration_score(p_value: float) -> float:
    if p_value < 0:
        return 0.0
    return max(0.0, 1.0 - p_value / COINTEGRATION_SCORE_PVALUE_CAP)


@dataclass(frozen=True)
class SignalFeatures:
    timestamp: str
    symbol: str
    spread: float
    zscore: float
    entry_z: float
    p_value: float
    cointegration_score: float
    volatility: float
    adx: float = 0.0
    ema_slope: float = 0.0
    volume_ratio: float = 0.0
    trend_detected: bool = False
    trend_confirmed: bool = False
    future_return_1h: float | None = None
    future_return_4h: float | None = None


@dataclass(frozen=True)
class LayerDecision:
    route: str
    execution_allowed: bool
    sample_required: bool
    reasons: list[str]
    why: str
    confidence: float
    risk: str
    next_action: str


class TradeEngine:
    """Strict execution gate. It never creates samples or relaxes risk checks."""

    def __init__(self, cointegration_threshold: float = TRADE_ENGINE_SCORE_THRESHOLD) -> None:
        self.cointegration_threshold = cointegration_threshold

    def decide(self, features: SignalFeatures, blocking_reasons: list[str]) -> LayerDecision:
        reasons = list(blocking_reasons)
        if features.cointegration_score <= self.cointegration_threshold:
            reasons.append("cointegration_score_not_trade_grade")
        allowed = not reasons
        return LayerDecision(
            route="trade_engine",
            execution_allowed=allowed,
            sample_required=False,
            reasons=reasons,
            why="多指标全部通过，允许进入严格执行层" if allowed else "严格执行层仍有阻断条件",
            confidence=max(0.0, min(1.0, features.cointegration_score)),
            risk="真实模拟盘下单路径，必须继续经过风控和交易所执行保护",
            next_action="execute_trade" if allowed else "wait_or_record_shadow",
        )


class SamplingEngine:
    """High-recall sampling gate. It can request records, never execution."""

    def __init__(
        self,
        budget_path: Path,
        daily_budget: int = DAILY_SAMPLE_BUDGET,
        dedup_window_seconds: int = DEFAULT_DEDUP_WINDOW_SECONDS,
        max_samples_per_bucket_per_hour: int = DEFAULT_MAX_SAMPLES_PER_BUCKET_PER_HOUR,
    ) -> None:
        self.budget_path = budget_path
        self.daily_budget = max(0, int(daily_budget))
        self.dedup_window_seconds = max(0, int(dedup_window_seconds))
        self.max_samples_per_bucket_per_hour = max(0, int(max_samples_per_bucket_per_hour))
        self._state = self._load_state()

    def decide(self, features: SignalFeatures) -> LayerDecision:
        reasons = self._sampling_reasons(features)
        if self._samples_today() < self.daily_budget:
            reasons.append("daily_sampling_budget_not_met")
        sample_required = bool(reasons)
        return LayerDecision(
            route="sampling_engine",
            execution_allowed=False,
            sample_required=sample_required,
            reasons=reasons,
            why="采样层发现边界或预算样本，记录训练数据但不下单" if sample_required else "采样预算已满足且不是边界样本",
            confidence=max(0.0, min(1.0, features.cointegration_score)),
            risk="采样信号不是交易信号，禁止绕过 Trade Engine",
            next_action="record_sample" if sample_required else "observe",
        )

    def record_sample_count(self, count: int = 1) -> None:
        self._reset_daily_state_if_needed()
        today = date.today().isoformat()
        self._state["date"] = today
        self._state["count"] = self._samples_today() + max(0, int(count))
        self._save_state()

    def enrich_sample(self, features: SignalFeatures, direction: str = "") -> dict[str, Any]:
        zscore_bucket = round(float(features.zscore), 1)
        cointegration_score_bucket = round(float(features.cointegration_score), 1)
        volatility_bucket = self._volatility_bucket(features.volatility)
        trend_bucket = "confirmed" if features.trend_confirmed else ("detected" if features.trend_detected else "none")
        regime_bucket = f"{volatility_bucket}:{trend_bucket}:{cointegration_score_bucket}:{zscore_bucket}"
        hash_payload = f"{features.symbol}|{direction}|{regime_bucket}"
        sample_hash = hashlib.sha256(hash_payload.encode("utf-8")).hexdigest()[:24]
        return {
            "sample_hash": sample_hash,
            "zscore_bucket": zscore_bucket,
            "cointegration_score_bucket": cointegration_score_bucket,
            "volatility_bucket": volatility_bucket,
            "trend_bucket": trend_bucket,
            "regime_bucket": regime_bucket,
        }

    def should_record_sample(self, metadata: dict[str, Any], timestamp: str | None = None) -> tuple[bool, str]:
        self._reset_daily_state_if_needed()
        now = _parse_datetime(timestamp) or datetime.now(UTC)
        sample_hash = str(metadata.get("sample_hash") or "")
        regime_bucket = str(metadata.get("regime_bucket") or "unknown")
        self._prune_recent(now)
        if self.dedup_window_seconds and sample_hash:
            for item in self._state.setdefault("recent_samples", []):
                if item.get("sample_hash") != sample_hash:
                    continue
                item_time = _parse_datetime(str(item.get("recorded_at") or ""))
                if item_time and (now - item_time).total_seconds() <= self.dedup_window_seconds:
                    self._state["dedup_skipped_count"] = int(self._state.get("dedup_skipped_count") or 0) + 1
                    self._save_state()
                    return False, "dedup_window"
        hour_key = f"{now.strftime('%Y-%m-%dT%H')}:00|{regime_bucket}"
        bucket_counts = self._state.setdefault("bucket_hour_counts", {})
        if self.max_samples_per_bucket_per_hour and int(bucket_counts.get(hour_key) or 0) >= self.max_samples_per_bucket_per_hour:
            self._state["bucket_limit_skipped_count"] = int(self._state.get("bucket_limit_skipped_count") or 0) + 1
            self._save_state()
            return False, "bucket_hour_limit"
        return True, ""

    def record_sample_acceptance(self, metadata: dict[str, Any], timestamp: str | None = None) -> None:
        self._reset_daily_state_if_needed()
        now = _parse_datetime(timestamp) or datetime.now(UTC)
        sample_hash = str(metadata.get("sample_hash") or "")
        regime_bucket = str(metadata.get("regime_bucket") or "unknown")
        if sample_hash:
            self._state.setdefault("recent_samples", []).append(
                {"sample_hash": sample_hash, "recorded_at": now.isoformat(timespec="seconds")}
            )
        hour_key = f"{now.strftime('%Y-%m-%dT%H')}:00|{regime_bucket}"
        bucket_counts = self._state.setdefault("bucket_hour_counts", {})
        bucket_counts[hour_key] = int(bucket_counts.get(hour_key) or 0) + 1
        by_regime = self._state.setdefault("samples_by_regime_bucket", {})
        by_regime[regime_bucket] = int(by_regime.get(regime_bucket) or 0) + 1
        self.record_sample_count()

    def _sampling_reasons(self, features: SignalFeatures) -> list[str]:
        reasons: list[str] = []
        lower = abs(features.entry_z) * 0.6
        upper = abs(features.entry_z)
        abs_z = abs(features.zscore)
        if lower < abs_z < upper:
            reasons.append("near_miss_zscore")
        if SHADOW_SCORE_THRESHOLD < features.cointegration_score <= TRADE_ENGINE_SCORE_THRESHOLD:
            reasons.append("borderline_cointegration_score")
        if features.trend_detected and not features.trend_confirmed:
            reasons.append("trend_detected_not_confirmed")
        return reasons

    def _samples_today(self) -> int:
        self._reset_daily_state_if_needed()
        if self._state.get("date") != date.today().isoformat():
            return 0
        return int(self._state.get("count") or 0)

    def _load_state(self) -> dict[str, Any]:
        try:
            state = json.loads(self.budget_path.read_text(encoding="utf-8"))
        except Exception:
            state = {}
        defaults = {
            "date": date.today().isoformat(),
            "count": 0,
            "recent_samples": [],
            "bucket_hour_counts": {},
            "dedup_skipped_count": 0,
            "bucket_limit_skipped_count": 0,
            "samples_by_regime_bucket": {},
        }
        defaults.update(state if isinstance(state, dict) else {})
        return defaults

    def _save_state(self) -> None:
        self.budget_path.parent.mkdir(parents=True, exist_ok=True)
        self.budget_path.write_text(json.dumps(self._state, ensure_ascii=False, indent=2), encoding="utf-8")

    def _reset_daily_state_if_needed(self) -> None:
        today = date.today().isoformat()
        if self._state.get("date") == today:
            return
        self._state.update(
            {
                "date": today,
                "count": 0,
                "recent_samples": [],
                "bucket_hour_counts": {},
                "dedup_skipped_count": 0,
                "bucket_limit_skipped_count": 0,
                "samples_by_regime_bucket": {},
            }
        )

    def _prune_recent(self, now: datetime) -> None:
        if not self.dedup_window_seconds:
            return
        keep_after = now - timedelta(seconds=self.dedup_window_seconds)
        kept = []
        for item in self._state.setdefault("recent_samples", []):
            item_time = _parse_datetime(str(item.get("recorded_at") or ""))
            if item_time and item_time >= keep_after:
                kept.append(item)
        self._state["recent_samples"] = kept

    def _volatility_bucket(self, volatility: float) -> str:
        value = abs(float(volatility or 0.0))
        if value < 0.008:
            return "low"
        if value < 0.018:
            return "mid"
        return "high"


class ShadowTradeEngine:
    """Shadow trade recorder. It is intentionally unable to call an exchange client."""

    def __init__(self, path: Path) -> None:
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def record(self, sample_type: str, features: SignalFeatures, decision: LayerDecision, **extra: Any) -> dict[str, Any]:
        record = {
            "timestamp": features.timestamp or datetime.now(UTC).isoformat(timespec="seconds"),
            "sample_type": sample_type,
            "symbol": features.symbol,
            "spread": features.spread,
            "zscore": features.zscore,
            "entry_z": features.entry_z,
            "p_value": features.p_value,
            "cointegration_score": features.cointegration_score,
            "volatility": features.volatility,
            "adx": features.adx,
            "ema_slope": features.ema_slope,
            "volume_ratio": features.volume_ratio,
            "future_return_1h": features.future_return_1h,
            "future_return_4h": features.future_return_4h,
            "label_status": "pending_future_return_fill",
            "label_filled_at": "",
            "label_error": "",
            "trade": 1 if sample_type == "trade_candidate" else 0,
            "why": decision.why,
            "evidence": ",".join(decision.reasons),
            "confidence": decision.confidence,
            "risk": decision.risk,
            "next_action": decision.next_action,
            **extra,
        }
        record["execution_allowed"] = False
        with self.path.open("a", encoding="utf-8") as file:
            file.write(json.dumps(record, ensure_ascii=False, default=str) + "\n")
        return record


class DatasetBuilder:
    """Appends auditable training rows from shadow and real trade samples."""

    FIELDNAMES = [
        "timestamp",
        "sample_type",
        "strategy_branch",
        "label_target",
        "symbol",
        "spread",
        "p_value",
        "cointegration_score",
        "zscore",
        "entry_z",
        "adx",
        "volume_ratio",
        "ema_slope",
        "volatility",
        "direction",
        "beta",
        "sample_hash",
        "zscore_bucket",
        "cointegration_score_bucket",
        "volatility_bucket",
        "trend_bucket",
        "regime_bucket",
        "regime_type",
        "regime_confidence",
        "regime_stability",
        "regime_transition_risk",
        "volatility_regime",
        "trend_regime",
        "liquidity_regime",
        "stationarity_regime",
        "correlation_regime",
        "allowed_strategy_families",
        "no_data_leakage_detected",
        "regime_reason",
        "block_reasons_raw",
        "block_reasons",
        "block_reason_count",
        "primary_block_reason",
        *[f"block_{key}" for key in BLOCK_REASON_KEYS],
        "trade",
        "future_return_15m",
        "future_return_30m",
        "future_return_1h",
        "future_return_4h",
        "future_spread_return_15m",
        "future_spread_return_30m",
        "future_spread_return_1h",
        "future_spread_return_4h",
        "max_favorable_excursion_1h",
        "max_adverse_excursion_1h",
        "max_favorable_excursion_4h",
        "max_adverse_excursion_4h",
        "label_status",
        "label_filled_at",
        "label_error",
        "label_generated_at",
        "label_method",
        "execution_allowed",
        "source",
    ]

    def __init__(self, path: Path) -> None:
        self.path = path
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self._ensure_file()

    def append(self, sample: dict[str, Any], source: str) -> None:
        block_reasons = sample.get("block_reasons") if isinstance(sample.get("block_reasons"), dict) else {}
        row = {name: sample.get(name, "") for name in self.FIELDNAMES}
        row["block_reasons"] = json.dumps(block_reasons, ensure_ascii=False, sort_keys=True) if block_reasons else sample.get("block_reasons", "")
        for key in BLOCK_REASON_KEYS:
            row[f"block_{key}"] = int(bool(block_reasons.get(key)))
        row["trade"] = sample.get("trade", 0)
        row["label_status"] = sample.get("label_status") or "pending_future_return_fill"
        row["label_method"] = sample.get("label_method") or "pending_future_return_fill"
        row["source"] = source
        with self.path.open("a", encoding="utf-8", newline="") as file:
            csv.DictWriter(file, fieldnames=self.FIELDNAMES).writerow(row)

    def _ensure_file(self) -> None:
        if self.path.exists():
            self._upgrade_existing_file()
            return
        with self.path.open("w", encoding="utf-8", newline="") as file:
            csv.DictWriter(file, fieldnames=self.FIELDNAMES).writeheader()

    def _upgrade_existing_file(self) -> None:
        try:
            with self.path.open("r", encoding="utf-8", newline="") as file:
                reader = csv.DictReader(file)
                old_fieldnames = reader.fieldnames or []
                if all(name in old_fieldnames for name in self.FIELDNAMES):
                    return
                rows = list(reader)
        except Exception:
            return
        backup = self.path.with_suffix(self.path.suffix + ".bak")
        if not backup.exists():
            backup.write_text(self.path.read_text(encoding="utf-8"), encoding="utf-8")
        with self.path.open("w", encoding="utf-8", newline="") as file:
            writer = csv.DictWriter(file, fieldnames=self.FIELDNAMES)
            writer.writeheader()
            for row in rows:
                writer.writerow({name: row.get(name, "") for name in self.FIELDNAMES})


def as_event_payload(decision: LayerDecision) -> dict[str, Any]:
    return {
        "layer_route": decision.route,
        "execution_allowed": decision.execution_allowed,
        "sample_required": decision.sample_required,
        "layer_reasons": decision.reasons,
        "why_layer": decision.why,
        "confidence": decision.confidence,
        "risk": decision.risk,
        "next_action": decision.next_action,
    }


def structured_block_reasons(raw_reasons: list[str] | tuple[str, ...] | str | None) -> dict[str, Any]:
    if raw_reasons is None:
        raw: list[str] = []
    elif isinstance(raw_reasons, str):
        raw = [item.strip() for item in raw_reasons.split(",") if item.strip()]
    else:
        raw = [str(item).strip() for item in raw_reasons if str(item).strip()]
    normalized = {_normalize_block_reason(item) for item in raw}
    block_reasons = {key: key in normalized for key in BLOCK_REASON_KEYS}
    active = [key for key, active_value in block_reasons.items() if active_value]
    primary = sorted(active, key=lambda key: BLOCK_REASON_PRIORITY.get(key, 999))[0] if active else ""
    return {
        "block_reasons_raw": ",".join(raw),
        "block_reasons": block_reasons,
        "block_reason_count": len(active),
        "primary_block_reason": primary,
    }


def _normalize_block_reason(reason: str) -> str:
    value = reason.strip()
    if value.startswith("edge_less_than_") and value.endswith("x_cost"):
        return "edge_less_than_cost"
    aliases = {
        "api_degraded_cooldown": "api_cooldown",
        "adf_failed_twice": "adf_failed",
        "beta_jump_too_large": "beta_jump",
        "trend_detected_not_confirmed": "trend_not_confirmed",
        "near_miss_zscore": "z_not_extreme",
        "borderline_cointegration_score": "cointegration_score_not_trade_grade",
    }
    return aliases.get(value, value)


def _parse_datetime(value: str | None) -> datetime | None:
    if not value:
        return None
    text = str(value).strip()
    if not text:
        return None
    try:
        if text.endswith("Z"):
            text = text[:-1] + "+00:00"
        parsed = datetime.fromisoformat(text)
        if parsed.tzinfo is None:
            parsed = parsed.replace(tzinfo=UTC)
        return parsed.astimezone(UTC)
    except ValueError:
        return None
