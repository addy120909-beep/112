from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from regime.regime_reporter import RegimeReporter  # noqa: E402


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run V4.0-AC regime classifier over the training dataset.")
    parser.add_argument("--dataset-path", type=Path, default=ROOT / "策略交易日志" / "training_dataset.csv")
    parser.add_argument("--regime-samples-path", type=Path, default=ROOT / "策略交易日志" / "regime_samples.jsonl")
    parser.add_argument("--report-md-path", type=Path, default=ROOT / "策略交易日志" / "regime_report.md")
    parser.add_argument("--report-json-path", type=Path, default=ROOT / "策略交易日志" / "regime_report.json")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    report = RegimeReporter(
        args.dataset_path,
        args.regime_samples_path,
        args.report_md_path,
        args.report_json_path,
    ).run()
    print(json.dumps({"status": report.get("status"), "total_rows": report.get("total_rows", 0)}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
