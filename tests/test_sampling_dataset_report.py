from __future__ import annotations

import csv
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.analyze_sampling_dataset import analyze_dataset, write_reports  # noqa: E402


class SamplingDatasetReportTest(unittest.TestCase):
    def test_missing_csv_returns_missing_status(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            report = analyze_dataset(Path(tmp) / "missing.csv")

            self.assertEqual(report["status"], "missing")
            self.assertEqual(report["total_samples"], 0)

    def test_report_handles_small_dataset(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            dataset_path = Path(tmp) / "training_dataset.csv"
            with dataset_path.open("w", encoding="utf-8", newline="") as file:
                writer = csv.DictWriter(
                    file,
                    fieldnames=[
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
                        "sample_type",
                    ],
                )
                writer.writeheader()
                writer.writerow(
                    {
                        "label_status": "filled",
                        "strategy_branch": "stat_arb",
                        "cointegration_score_bucket": "0.6",
                        "zscore_bucket": "0.8",
                        "future_spread_return_1h": "0.01",
                        "future_spread_return_4h": "0.02",
                        "max_favorable_excursion_1h": "0.015",
                        "max_adverse_excursion_1h": "-0.004",
                        "block_reasons": "{\"edge_less_than_cost\": true}",
                        "primary_block_reason": "edge_less_than_cost",
                        "sample_type": "near_miss",
                    }
                )

            report = analyze_dataset(dataset_path)
            write_reports(report, Path(tmp) / "report.md", Path(tmp) / "report.json")

            self.assertEqual(report["status"], "ok")
            self.assertEqual(report["filled_samples"], 1)
            self.assertTrue((Path(tmp) / "report.md").exists())
            self.assertTrue((Path(tmp) / "report.json").exists())


if __name__ == "__main__":
    unittest.main()
