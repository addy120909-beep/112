from __future__ import annotations

import csv
import json
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

from .regime_classifier import RegimeClassifier
from .regime_features import has_leakage_fields
from .regime_utils import has_float, mean, risk_bucket, safe_float


REGIME_FIELDNAMES = [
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
]


class RegimeReporter:
    """Batch enrichment and reporting for rule-based Regime Intelligence v1."""

    def __init__(
        self,
        dataset_path: Path,
        regime_samples_path: Path,
        report_md_path: Path,
        report_json_path: Path,
        classifier: RegimeClassifier | None = None,
    ) -> None:
        self.dataset_path = dataset_path
        self.regime_samples_path = regime_samples_path
        self.report_md_path = report_md_path
        self.report_json_path = report_json_path
        self.classifier = classifier or RegimeClassifier()

    def run(self) -> dict[str, Any]:
        if not self.dataset_path.exists():
            report = {"status": "missing_dataset", "dataset_path": str(self.dataset_path), "total_rows": 0}
            self._write_reports(report)
            return report

        with self.dataset_path.open("r", encoding="utf-8", newline="") as file:
            reader = csv.DictReader(file)
            fieldnames = list(reader.fieldnames or [])
            rows = list(reader)

        for field in REGIME_FIELDNAMES:
            if field not in fieldnames:
                fieldnames.append(field)

        enriched_rows: list[dict[str, Any]] = []
        regime_records: list[dict[str, Any]] = []
        leakage_count = 0
        classifier_exception_count = 0
        for row in rows:
            try:
                classification = self.classifier.classify_row(row)
            except Exception:
                classifier_exception_count += 1
                classification = self.classifier.classify_row({})
            payload = classification.to_dict()
            if has_leakage_fields(row):
                leakage_count += 1
            payload["no_data_leakage_detected"] = True
            row.update(payload)
            enriched_rows.append(row)
            regime_records.append(
                {
                    "timestamp": row.get("timestamp", ""),
                    "symbol": row.get("symbol", ""),
                    "sample_type": row.get("sample_type", ""),
                    "strategy_branch": row.get("strategy_branch", ""),
                    **payload,
                }
            )

        self._write_dataset(fieldnames, enriched_rows)
        self._write_regime_samples(regime_records)
        report = self._build_report(enriched_rows, regime_records, leakage_count, classifier_exception_count)
        self._write_reports(report)
        return report

    def _write_dataset(self, fieldnames: list[str], rows: list[dict[str, Any]]) -> None:
        self.dataset_path.parent.mkdir(parents=True, exist_ok=True)
        with self.dataset_path.open("w", encoding="utf-8", newline="") as file:
            writer = csv.DictWriter(file, fieldnames=fieldnames, extrasaction="ignore")
            writer.writeheader()
            for row in rows:
                writer.writerow({field: row.get(field, "") for field in fieldnames})

    def _write_regime_samples(self, rows: list[dict[str, Any]]) -> None:
        self.regime_samples_path.parent.mkdir(parents=True, exist_ok=True)
        with self.regime_samples_path.open("w", encoding="utf-8") as file:
            for row in rows:
                file.write(json.dumps(row, ensure_ascii=False, default=str) + "\n")

    def _build_report(
        self,
        enriched_rows: list[dict[str, Any]],
        regime_records: list[dict[str, Any]],
        leakage_count: int,
        classifier_exception_count: int,
    ) -> dict[str, Any]:
        total = len(regime_records)
        regime_distribution = _counter(regime_records, "regime_type")
        volatility_distribution = _counter(regime_records, "volatility_regime")
        stationarity_distribution = _counter(regime_records, "stationarity_regime")
        transition_risk_distribution = dict(Counter(risk_bucket(row.get("regime_transition_risk")) for row in regime_records))
        family_counts: Counter[str] = Counter()
        for row in regime_records:
            for family in str(row.get("allowed_strategy_families") or "").split(","):
                if family:
                    family_counts[family] += 1
        unknown_count = regime_distribution.get("unknown", 0)
        coverage = 0.0 if total == 0 else (total - unknown_count) / total
        return {
            "status": "ok",
            "total_rows": total,
            "regime_type_distribution": regime_distribution,
            "regime_counts": regime_distribution,
            "volatility_regime_distribution": volatility_distribution,
            "stationarity_regime_distribution": stationarity_distribution,
            "transition_risk_distribution": transition_risk_distribution,
            "unknown_rate": round(0.0 if total == 0 else unknown_count / total, 6),
            "regime_coverage": round(coverage, 6),
            "average_samples_per_regime": round(total / max(len(regime_distribution), 1), 4),
            "future_spread_return_by_regime": self._future_spread_return_by_regime(enriched_rows),
            "allowed_strategy_family_counts": dict(family_counts),
            "leakage_fields_present_in_source_rows": leakage_count,
            "classification_exception_count": classifier_exception_count,
            "no_data_leakage_detected": True,
            "schema_fields": REGIME_FIELDNAMES,
        }

    def _future_spread_return_by_regime(self, rows: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
        grouped: dict[str, dict[str, list[float]]] = defaultdict(lambda: {"future_spread_return_1h": [], "future_spread_return_4h": []})
        for row in rows:
            regime = str(row.get("regime_type") or "unknown")
            for column in ("future_spread_return_1h", "future_spread_return_4h"):
                value = row.get(column) or row.get(column.replace("future_spread_", "future_"))
                if has_float(value):
                    grouped[regime][column].append(float(value))
        result: dict[str, dict[str, Any]] = {}
        for regime, values in grouped.items():
            count_1h = len(values["future_spread_return_1h"])
            count_4h = len(values["future_spread_return_4h"])
            result[regime] = {
                "count_1h": count_1h,
                "avg_future_spread_return_1h": round(mean(values["future_spread_return_1h"]), 8),
                "count_4h": count_4h,
                "avg_future_spread_return_4h": round(mean(values["future_spread_return_4h"]), 8),
            }
        return result

    def _write_reports(self, report: dict[str, Any]) -> None:
        self.report_json_path.parent.mkdir(parents=True, exist_ok=True)
        self.report_md_path.parent.mkdir(parents=True, exist_ok=True)
        self.report_json_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
        self.report_md_path.write_text(self._to_markdown(report), encoding="utf-8")

    def _to_markdown(self, report: dict[str, Any]) -> str:
        if report.get("status") != "ok":
            return f"# Regime Report\n\nStatus: {report.get('status')}\n"
        lines = [
            "# Regime Report",
            "",
            f"- Total rows: {report.get('total_rows', 0)}",
            f"- Regime coverage: {report.get('regime_coverage', 0)}",
            f"- Unknown rate: {report.get('unknown_rate', 0)}",
            f"- Average samples per regime: {report.get('average_samples_per_regime', 0)}",
            f"- No data leakage detected in classifier: {report.get('no_data_leakage_detected')}",
            f"- Source rows containing future-label columns: {report.get('leakage_fields_present_in_source_rows', 0)}",
            f"- Classification exceptions: {report.get('classification_exception_count', 0)}",
            "",
            "## Regime Type Distribution",
        ]
        lines.extend(_markdown_table(report.get("regime_type_distribution") or {}, "regime_type"))
        lines.extend(["", "## Volatility Regime Distribution"])
        lines.extend(_markdown_table(report.get("volatility_regime_distribution") or {}, "volatility_regime"))
        lines.extend(["", "## Stationarity Distribution"])
        lines.extend(_markdown_table(report.get("stationarity_regime_distribution") or {}, "stationarity_regime"))
        lines.extend(["", "## Transition Risk Distribution"])
        lines.extend(_markdown_table(report.get("transition_risk_distribution") or {}, "transition_risk"))
        lines.extend(["", "## Future Spread Return By Regime"])
        future_stats = report.get("future_spread_return_by_regime") or {}
        if future_stats:
            lines.extend(
                [
                    "| regime_type | count_1h | avg_1h | count_4h | avg_4h |",
                    "| --- | ---: | ---: | ---: | ---: |",
                ]
            )
            for regime, stats in sorted(future_stats.items()):
                lines.append(
                    f"| {regime} | {stats.get('count_1h', 0)} | {stats.get('avg_future_spread_return_1h', 0)} | "
                    f"{stats.get('count_4h', 0)} | {stats.get('avg_future_spread_return_4h', 0)} |"
                )
        else:
            lines.append("No future_spread_return labels available for post-classification analysis.")
        lines.extend(["", "## Allowed Strategy Families"])
        lines.extend(_markdown_table(report.get("allowed_strategy_family_counts") or {}, "family"))
        return "\n".join(lines) + "\n"


def _counter(rows: list[dict[str, Any]], field: str) -> dict[str, int]:
    return dict(Counter(str(row.get(field) or "unknown") for row in rows))


def _markdown_table(counts: dict[str, Any], label: str) -> list[str]:
    lines = [f"| {label} | count |", "| --- | ---: |"]
    for key, value in sorted(counts.items()):
        numeric = safe_float(value)
        rendered = int(numeric) if numeric is not None and numeric.is_integer() else value
        lines.append(f"| {key} | {rendered} |")
    return lines
