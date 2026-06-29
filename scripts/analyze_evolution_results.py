from __future__ import annotations

import argparse
import csv
import json
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any


ROOT = Path(__file__).resolve().parents[1]


def analyze(output_dir: Path) -> dict[str, Any]:
    fitness_path = output_dir / "evolution_fitness_report.csv"
    promotion_path = output_dir / "promotion_gate_report.json"
    rows = _read_csv(fitness_path)
    promotion = _read_json(promotion_path).get("promotion", [])
    mutated_dir = ROOT / "strategy_genomes" / "mutated"
    family_scores: dict[str, list[float]] = defaultdict(list)
    for row in rows:
        family_scores[str(row.get("family") or "unknown")].append(_float(row.get("fitness_score")))
    candidates = [row for row in promotion if row.get("candidate_strategy")]
    rejected = [row for row in promotion if row.get("promotion_status") in {"rejected", "failed"}]
    overfit = sorted(rows, key=lambda row: _float(row.get("overfit_penalty")), reverse=True)
    insufficient = [row for row in rows if row.get("fitness_status") == "insufficient_data"]
    return {
        "genome_count": len(rows),
        "mutated_genome_count": len(list(mutated_dir.glob("*.json"))) if mutated_dir.exists() else 0,
        "rejected_count": len(rejected),
        "candidate_count": len(candidates),
        "best_by_family": {
            family: round(sum(values) / len(values), 6) if values else 0.0
            for family, values in sorted(family_scores.items())
        },
        "status_counts": dict(Counter(row.get("fitness_status") or "unknown" for row in rows)),
        "highest_overfit_risk": overfit[0].get("strategy_id") if overfit else "",
        "insufficient_data_genomes": [row.get("strategy_id") for row in insufficient],
    }


def write_report(report: dict[str, Any], md_path: Path, json_path: Path) -> None:
    md_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.parent.mkdir(parents=True, exist_ok=True)
    json_path.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    lines = [
        "# Evolution Analysis Report",
        "",
        f"- Genome count: {report.get('genome_count', 0)}",
        f"- Mutated genome count: {report.get('mutated_genome_count', 0)}",
        f"- Rejected count: {report.get('rejected_count', 0)}",
        f"- Candidate count: {report.get('candidate_count', 0)}",
        f"- Highest overfit risk: {report.get('highest_overfit_risk', '')}",
        "",
        "## Average Fitness By Family",
        "| family | avg_fitness |",
        "| --- | ---: |",
    ]
    for family, score in (report.get("best_by_family") or {}).items():
        lines.append(f"| {family} | {score} |")
    md_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Analyze V4.0-AC evolution reports.")
    parser.add_argument("--output-dir", type=Path, default=ROOT / "策略交易日志")
    parser.add_argument("--report-md-path", type=Path, default=ROOT / "策略交易日志" / "evolution_analysis_report.md")
    parser.add_argument("--report-json-path", type=Path, default=ROOT / "策略交易日志" / "evolution_analysis_report.json")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    report = analyze(args.output_dir)
    write_report(report, args.report_md_path, args.report_json_path)
    print(json.dumps({"genome_count": report.get("genome_count", 0), "candidate_count": report.get("candidate_count", 0)}, ensure_ascii=False))
    return 0


def _read_csv(path: Path) -> list[dict[str, Any]]:
    if not path.exists():
        return []
    with path.open("r", encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


def _read_json(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    return json.loads(path.read_text(encoding="utf-8"))


def _float(value: Any) -> float:
    try:
        if value in (None, ""):
            return 0.0
        return float(value)
    except (TypeError, ValueError):
        return 0.0


if __name__ == "__main__":
    raise SystemExit(main())
