from __future__ import annotations

import argparse
import csv
import json
import statistics
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]
DEFAULT_LOG_DIR = ROOT / "策略交易日志"


def analyze_dataset(dataset_path: Path) -> dict[str, Any]:
    if not dataset_path.exists():
        return {"status": "missing", "message": f"CSV not found: {dataset_path}", "total_samples": 0}
    with dataset_path.open("r", encoding="utf-8", newline="") as file:
        reader = csv.DictReader(file)
        rows = list(reader)
        columns = set(reader.fieldnames or [])
    report: dict[str, Any] = {
        "status": "ok",
        "dataset_path": str(dataset_path),
        "total_samples": len(rows),
        "missing_columns": [],
    }
    required = [
        "label_status",
        "strategy_branch",
        "cointegration_score_bucket",
        "zscore_bucket",
        "future_spread_return_1h",
        "future_spread_return_4h",
        "max_favorable_excursion_1h",
        "max_adverse_excursion_1h",
        "block_reasons",
        "primary_block_reason",
        "trend_detected",
        "trend_confirmed",
        "sample_type",
    ]
    report["missing_columns"] = [column for column in required if column not in columns]
    report["label_status"] = dict(Counter(row.get("label_status") or "missing" for row in rows))
    report["filled_samples"] = report["label_status"].get("filled", 0)
    report["pending_samples"] = report["label_status"].get("pending_future_return_fill", 0)
    report["error_samples"] = report["label_status"].get("error", 0)
    report["branch_counts"] = dict(Counter(row.get("strategy_branch") or "missing" for row in rows))
    report["branch_ratio"] = _ratios(report["branch_counts"], len(rows))
    report["cointegration_score_buckets"] = _bucket_stats(rows, "cointegration_score_bucket", "future_spread_return_1h", "future_spread_return_4h")
    report["zscore_buckets"] = _bucket_stats(
        rows,
        "zscore_bucket",
        "future_spread_return_1h",
        "max_favorable_excursion_1h",
        "max_adverse_excursion_1h",
    )
    report["block_reason_counts"] = _block_reason_counts(rows)
    report["primary_block_reason_returns"] = _primary_reason_returns(rows)
    report["trend_detected_unconfirmed"] = _filtered_return_stats(
        rows,
        lambda row: _is_true(row.get("trend_detected")) and not _is_true(row.get("trend_confirmed")),
        "future_return_1h",
    )
    report["edge_less_than_cost"] = _filtered_return_stats(
        rows,
        lambda row: "edge_less_than_cost" in str(row.get("primary_block_reason") or row.get("block_reasons") or ""),
        "future_spread_return_1h",
    )
    report["near_miss_positive_zone"] = _filtered_return_stats(
        rows,
        lambda row: row.get("sample_type") == "near_miss",
        "future_spread_return_1h",
    )
    return report


def write_reports(report: dict[str, Any], markdown_path: Path, json_path: Path) -> None:
    markdown_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    markdown_path.write_text(_to_markdown(report), encoding="utf-8")


def _bucket_stats(rows: list[dict[str, Any]], bucket_column: str, *value_columns: str) -> dict[str, dict[str, Any]]:
    buckets: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        buckets[row.get(bucket_column) or "missing"].append(row)
    result: dict[str, dict[str, Any]] = {}
    for bucket, bucket_rows in sorted(buckets.items()):
        stats: dict[str, Any] = {"count": len(bucket_rows)}
        primary_values = [_to_float(row.get(value_columns[0])) for row in bucket_rows if _has_float(row.get(value_columns[0]))] if value_columns else []
        stats["win_rate"] = _win_rate(primary_values)
        for column in value_columns:
            values = [_to_float(row.get(column)) for row in bucket_rows if _has_float(row.get(column))]
            stats[f"avg_{column}"] = statistics.mean(values) if values else "missing"
        result[bucket] = stats
    return result


def _block_reason_counts(rows: list[dict[str, Any]]) -> dict[str, int]:
    counts: Counter[str] = Counter()
    for row in rows:
        text = str(row.get("block_reasons") or "")
        try:
            payload = json.loads(text) if text else {}
            for key, active in payload.items():
                if active:
                    counts[key] += 1
        except json.JSONDecodeError:
            for item in text.split(","):
                if item.strip():
                    counts[item.strip()] += 1
    return dict(counts)


def _primary_reason_returns(rows: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    grouped: dict[str, list[float]] = defaultdict(list)
    for row in rows:
        reason = row.get("primary_block_reason") or "missing"
        value = row.get("future_spread_return_1h") or row.get("future_return_1h")
        if _has_float(value):
            grouped[reason].append(_to_float(value))
    return {
        reason: {"count": len(values), "avg_return": statistics.mean(values) if values else "missing", "win_rate": _win_rate(values)}
        for reason, values in sorted(grouped.items())
    }


def _filtered_return_stats(rows: list[dict[str, Any]], predicate: Any, return_column: str) -> dict[str, Any]:
    selected = [row for row in rows if predicate(row)]
    values = [_to_float(row.get(return_column)) for row in selected if _has_float(row.get(return_column))]
    return {
        "count": len(selected),
        "labeled_count": len(values),
        "avg_return": statistics.mean(values) if values else "missing",
        "win_rate": _win_rate(values),
        "positive_count": sum(1 for value in values if value > 0),
    }


def _to_markdown(report: dict[str, Any]) -> str:
    if report.get("status") == "missing":
        return f"# Sampling Dataset Report\n\n{report.get('message')}\n"
    lines = [
        "# Sampling Dataset Report",
        "",
        f"- Total samples: {report['total_samples']}",
        f"- Filled labels: {report.get('filled_samples', 0)}",
        f"- Pending labels: {report.get('pending_samples', 0)}",
        f"- Error labels: {report.get('error_samples', 0)}",
        f"- Missing columns: {', '.join(report.get('missing_columns') or []) or 'none'}",
        "",
        "## Branch Mix",
        _dict_table(report.get("branch_ratio", {}), ["branch", "ratio"]),
        "",
        "## Cointegration Score Buckets",
        _nested_table(report.get("cointegration_score_buckets", {})),
        "",
        "## ZScore Buckets",
        _nested_table(report.get("zscore_buckets", {})),
        "",
        "## Block Reasons",
        _dict_table(report.get("block_reason_counts", {}), ["reason", "count"]),
        "",
        "## Primary Block Reason Returns",
        _nested_table(report.get("primary_block_reason_returns", {})),
        "",
        "## Focus Checks",
        _nested_table(
            {
                "trend_detected_not_confirmed": report.get("trend_detected_unconfirmed", {}),
                "edge_less_than_cost": report.get("edge_less_than_cost", {}),
                "near_miss_positive_zone": report.get("near_miss_positive_zone", {}),
            }
        ),
        "",
    ]
    return "\n".join(lines)


def _dict_table(payload: dict[str, Any], headers: list[str]) -> str:
    lines = [f"| {headers[0]} | {headers[1]} |", "| --- | ---: |"]
    for key, value in sorted(payload.items()):
        lines.append(f"| {key} | {value} |")
    return "\n".join(lines)


def _nested_table(payload: dict[str, dict[str, Any]]) -> str:
    keys = sorted({key for values in payload.values() for key in values.keys()})
    if not keys:
        return "missing"
    lines = ["| bucket | " + " | ".join(keys) + " |", "| --- | " + " | ".join(["---:"] * len(keys)) + " |"]
    for bucket, values in sorted(payload.items()):
        lines.append("| " + str(bucket) + " | " + " | ".join(str(values.get(key, "missing")) for key in keys) + " |")
    return "\n".join(lines)


def _ratios(counts: dict[str, int], total: int) -> dict[str, str]:
    if total <= 0:
        return {key: "0.00%" for key in counts}
    return {key: f"{value / total:.2%}" for key, value in counts.items()}


def _win_rate(values: list[float]) -> str:
    if not values:
        return "missing"
    return f"{sum(1 for value in values if value > 0) / len(values):.2%}"


def _has_float(value: Any) -> bool:
    try:
        if value in (None, ""):
            return False
        float(value)
        return True
    except (TypeError, ValueError):
        return False


def _to_float(value: Any) -> float:
    return float(value)


def _is_true(value: Any) -> bool:
    return str(value).strip().lower() in {"1", "true", "yes", "y"}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Analyze Dual Core sampling dataset quality.")
    parser.add_argument("--dataset-path", type=Path, default=DEFAULT_LOG_DIR / "training_dataset.csv")
    parser.add_argument("--markdown-path", type=Path, default=DEFAULT_LOG_DIR / "sampling_dataset_report.md")
    parser.add_argument("--json-path", type=Path, default=DEFAULT_LOG_DIR / "sampling_dataset_report.json")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    report = analyze_dataset(args.dataset_path)
    write_reports(report, args.markdown_path, args.json_path)
    print(json.dumps({"status": report.get("status"), "total_samples": report.get("total_samples", 0)}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
