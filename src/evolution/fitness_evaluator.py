from __future__ import annotations

import csv
import json
import statistics
from collections import Counter
from pathlib import Path
from typing import Any


class FitnessEvaluator:
    def __init__(
        self,
        dataset_path: Path,
        min_fitness_samples: int = 100,
        cost_column: str = "expected_cost_pct",
    ) -> None:
        self.dataset_path = dataset_path
        self.min_fitness_samples = max(0, int(min_fitness_samples))
        self.cost_column = cost_column

    def evaluate(self, genomes: list[dict[str, Any]]) -> list[dict[str, Any]]:
        rows = self._load_filled_rows()
        return [self.evaluate_genome(genome, rows) for genome in genomes]

    def evaluate_genome(self, genome: dict[str, Any], rows: list[dict[str, Any]]) -> dict[str, Any]:
        matched = self._matched_rows(genome, rows)
        filled_count = len(matched)
        returns_1h = [_float(row.get("future_spread_return_1h") or row.get("future_return_1h")) for row in matched if _has_float(row.get("future_spread_return_1h") or row.get("future_return_1h"))]
        returns_4h = [_float(row.get("future_spread_return_4h") or row.get("future_return_4h")) for row in matched if _has_float(row.get("future_spread_return_4h") or row.get("future_return_4h"))]
        mfe_1h = [_float(row.get("max_favorable_excursion_1h")) for row in matched if _has_float(row.get("max_favorable_excursion_1h"))]
        mae_1h = [_float(row.get("max_adverse_excursion_1h")) for row in matched if _has_float(row.get("max_adverse_excursion_1h"))]
        costs = [_float(row.get(self.cost_column) or row.get("orderbook_cost")) for row in matched if _has_float(row.get(self.cost_column) or row.get("orderbook_cost"))]
        regime_values = [str(row.get("regime_type") or "unknown") for row in matched]
        dates = [str(row.get("timestamp") or "")[:10] for row in matched if row.get("timestamp")]
        regime_coverage = len(set(regime_values))
        avg_1h = statistics.mean(returns_1h) if returns_1h else 0.0
        avg_4h = statistics.mean(returns_4h) if returns_4h else 0.0
        win_1h = _win_rate(returns_1h)
        win_4h = _win_rate(returns_4h)
        avg_mfe = statistics.mean(mfe_1h) if mfe_1h else 0.0
        avg_mae = statistics.mean(mae_1h) if mae_1h else 0.0
        drawdown_proxy = abs(min(returns_4h or returns_1h or [0.0]))
        cost_efficiency = avg_4h - (statistics.mean(costs) if costs else 0.0)
        overfit_penalty = self._overfit_penalty(regime_values, dates, filled_count)
        sample_size_score = min(1.0, filled_count / max(self.min_fitness_samples, 1))
        return_score = _bounded_score(avg_4h * 50)
        win_rate_score = max(0.0, min(1.0, (win_4h - 0.45) / 0.2))
        mfe_mae_score = _bounded_score((avg_mfe + avg_mae) * 50)
        cost_score = _bounded_score(cost_efficiency * 80)
        stability_score = 1.0 - overfit_penalty
        fitness_score = (
            0.30 * return_score
            + 0.20 * win_rate_score
            + 0.15 * mfe_mae_score
            + 0.15 * cost_score
            + 0.10 * stability_score
            + 0.10 * sample_size_score
            - 0.30 * drawdown_proxy
            - 0.30 * overfit_penalty
        )
        status = self._status(filled_count, fitness_score, avg_4h, win_4h, overfit_penalty)
        return {
            "strategy_id": genome.get("strategy_id", ""),
            "family": genome.get("family", ""),
            "evaluated_sample_count": filled_count,
            "filled_label_count": filled_count,
            "regime_coverage": regime_coverage,
            "avg_future_spread_return_1h": round(avg_1h, 8),
            "avg_future_spread_return_4h": round(avg_4h, 8),
            "win_rate_1h": round(win_1h, 6),
            "win_rate_4h": round(win_4h, 6),
            "avg_mfe_1h": round(avg_mfe, 8),
            "avg_mae_1h": round(avg_mae, 8),
            "max_drawdown_proxy": round(drawdown_proxy, 8),
            "cost_efficiency": round(cost_efficiency, 8),
            "overfit_penalty": round(overfit_penalty, 6),
            "fitness_score": round(fitness_score, 6),
            "fitness_status": status,
        }

    def write_reports(self, rows: list[dict[str, Any]], csv_path: Path, md_path: Path, json_path: Path) -> None:
        csv_path.parent.mkdir(parents=True, exist_ok=True)
        md_path.parent.mkdir(parents=True, exist_ok=True)
        json_path.parent.mkdir(parents=True, exist_ok=True)
        fieldnames = [
            "strategy_id",
            "family",
            "evaluated_sample_count",
            "filled_label_count",
            "regime_coverage",
            "avg_future_spread_return_1h",
            "avg_future_spread_return_4h",
            "win_rate_1h",
            "win_rate_4h",
            "avg_mfe_1h",
            "avg_mae_1h",
            "max_drawdown_proxy",
            "cost_efficiency",
            "overfit_penalty",
            "fitness_score",
            "fitness_status",
        ]
        with csv_path.open("w", encoding="utf-8", newline="") as file:
            writer = csv.DictWriter(file, fieldnames=fieldnames)
            writer.writeheader()
            for row in rows:
                writer.writerow({field: row.get(field, "") for field in fieldnames})
        json_path.write_text(json.dumps({"fitness": rows}, ensure_ascii=False, indent=2), encoding="utf-8")
        md_path.write_text(self._markdown(rows), encoding="utf-8")

    def _load_filled_rows(self) -> list[dict[str, Any]]:
        if not self.dataset_path.exists():
            return []
        with self.dataset_path.open("r", encoding="utf-8", newline="") as file:
            return [row for row in csv.DictReader(file) if row.get("label_status") == "filled"]

    def _matched_rows(self, genome: dict[str, Any], rows: list[dict[str, Any]]) -> list[dict[str, Any]]:
        family = str(genome.get("family") or "")
        allowed_targets = {
            "stat_arb": {"stat_arb"},
            "trend": {"trend"},
            "hybrid_mean_reversion": {"stat_arb", "hybrid"},
            "hybrid_trend": {"trend", "hybrid"},
        }.get(family, set())
        if not allowed_targets:
            return rows
        return [row for row in rows if str(row.get("strategy_branch") or "") in allowed_targets or str(row.get("label_target") or "").startswith(family.replace("hybrid_", ""))]

    def _overfit_penalty(self, regimes: list[str], dates: list[str], count: int) -> float:
        if count <= 0:
            return 1.0
        penalty = 0.0
        regime_counts = Counter(regimes)
        date_counts = Counter(dates)
        if regime_counts and max(regime_counts.values()) / count > 0.8:
            penalty += 0.25
        if date_counts and max(date_counts.values()) / count > 0.5:
            penalty += 0.25
        if len(regime_counts) <= 1:
            penalty += 0.2
        return min(1.0, penalty)

    def _status(self, count: int, score: float, avg_4h: float, win_4h: float, overfit: float) -> str:
        if count < self.min_fitness_samples:
            return "insufficient_data"
        if avg_4h <= 0 or win_4h < 0.48:
            return "failed"
        if score >= 0.65 and overfit <= 0.25:
            return "strong"
        if score >= 0.45 and overfit <= 0.35:
            return "passed"
        return "neutral"

    def _markdown(self, rows: list[dict[str, Any]]) -> str:
        lines = ["# Evolution Fitness Report", "", "| strategy_id | family | samples | status | score |", "| --- | --- | ---: | --- | ---: |"]
        for row in rows:
            lines.append(
                f"| {row.get('strategy_id')} | {row.get('family')} | {row.get('filled_label_count')} | {row.get('fitness_status')} | {row.get('fitness_score')} |"
            )
        return "\n".join(lines) + "\n"


def _has_float(value: Any) -> bool:
    try:
        if value in (None, ""):
            return False
        float(value)
        return True
    except (TypeError, ValueError):
        return False


def _float(value: Any) -> float:
    return float(value)


def _win_rate(values: list[float]) -> float:
    if not values:
        return 0.0
    return sum(1 for value in values if value > 0) / len(values)


def _bounded_score(value: float) -> float:
    return max(0.0, min(1.0, 0.5 + value))
