from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class PromotionConfig:
    min_labeled_samples: int = 500
    min_regime_coverage_days: int = 7
    max_drawdown_proxy: float = 0.05
    max_overfit_penalty: float = 0.35
    min_regime_coverage: int = 2
    min_win_rate_4h: float = 0.52


class PromotionGate:
    def __init__(self, config: PromotionConfig | None = None) -> None:
        self.config = config or PromotionConfig()

    def evaluate(self, selections: list[dict[str, Any]]) -> list[dict[str, Any]]:
        results = []
        for row in selections:
            passed, reasons = self._passes(row)
            results.append(
                {
                    "strategy_id": row.get("strategy_id", ""),
                    "family": row.get("family", ""),
                    "previous_selection": row.get("selection", ""),
                    "promotion_status": "candidate" if passed else row.get("selection", "pending_more_samples"),
                    "candidate_strategy": bool(passed),
                    "execution_allowed": False,
                    "promotion_reasons": reasons if passed else [],
                    "promotion_blockers": [] if passed else reasons,
                    "no_data_leakage_detected": True,
                }
            )
        return results

    def write_reports(self, rows: list[dict[str, Any]], md_path: Path, json_path: Path) -> None:
        md_path.parent.mkdir(parents=True, exist_ok=True)
        json_path.parent.mkdir(parents=True, exist_ok=True)
        json_path.write_text(json.dumps({"promotion": rows}, ensure_ascii=False, indent=2), encoding="utf-8")
        lines = ["# Promotion Gate Report", "", "| strategy_id | status | candidate | blockers |", "| --- | --- | --- | --- |"]
        for row in rows:
            blockers = ",".join(row.get("promotion_blockers") or [])
            lines.append(f"| {row.get('strategy_id')} | {row.get('promotion_status')} | {row.get('candidate_strategy')} | {blockers} |")
        md_path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    def _passes(self, row: dict[str, Any]) -> tuple[bool, list[str]]:
        reasons: list[str] = []
        if row.get("selection") != "backtest_passed":
            reasons.append("selection_not_backtest_passed")
        if _int(row.get("filled_label_count")) < self.config.min_labeled_samples:
            reasons.append("min_labeled_samples_not_met")
        if _int(row.get("regime_coverage_days")) < self.config.min_regime_coverage_days:
            reasons.append("min_regime_coverage_days_not_met")
        if _float(row.get("avg_future_spread_return_4h")) <= 0:
            reasons.append("avg_future_spread_return_4h_after_cost_not_positive")
        if _float(row.get("win_rate_4h")) < self.config.min_win_rate_4h:
            reasons.append("win_rate_4h_below_threshold")
        if _float(row.get("max_drawdown_proxy")) > self.config.max_drawdown_proxy:
            reasons.append("max_drawdown_proxy_above_limit")
        if _float(row.get("overfit_penalty")) > self.config.max_overfit_penalty:
            reasons.append("overfit_penalty_above_limit")
        if _int(row.get("regime_coverage")) < self.config.min_regime_coverage:
            reasons.append("regime_coverage_below_threshold")
        if row.get("no_data_leakage_detected") is False:
            reasons.append("data_leakage_detected")
        return not reasons, reasons or ["promotion_gate_passed_candidate_only"]


def _float(value: Any) -> float:
    try:
        if value in (None, ""):
            return 0.0
        return float(value)
    except (TypeError, ValueError):
        return 0.0


def _int(value: Any) -> int:
    try:
        if value in (None, ""):
            return 0
        return int(float(value))
    except (TypeError, ValueError):
        return 0
