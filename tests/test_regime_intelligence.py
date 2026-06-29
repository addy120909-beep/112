from __future__ import annotations

import csv
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from regime.regime_classifier import RegimeClassifier  # noqa: E402
from regime.regime_reporter import REGIME_FIELDNAMES, RegimeReporter  # noqa: E402


class RegimeIntelligenceTest(unittest.TestCase):
    def test_missing_fields_returns_unknown_without_crash(self) -> None:
        result = RegimeClassifier().classify_row({"timestamp": "2026-06-28T00:00:00Z"})

        self.assertEqual(result.regime_type, "unknown")
        self.assertLessEqual(result.regime_confidence, 0.3)
        self.assertEqual(result.allowed_strategy_families, ["sampling_only"])

    def test_classifier_does_not_use_future_return_fields(self) -> None:
        row = {
            "cointegration_score": "0.8",
            "p_value": "0.04",
            "zscore": "0.5",
            "adx": "8",
            "ema_slope": "0",
            "volume_ratio": "1.2",
            "volatility": "0.01",
            "correlation": "0.9",
            "future_spread_return_4h": "-999",
            "max_favorable_excursion_1h": "-999",
        }
        without_future = dict(row)
        without_future.pop("future_spread_return_4h")
        without_future.pop("max_favorable_excursion_1h")

        self.assertEqual(RegimeClassifier().classify_row(row), RegimeClassifier().classify_row(without_future))

    def test_exact_rule_based_labels_and_allowed_families(self) -> None:
        classifier = RegimeClassifier()

        mean_reversion = classifier.classify_row(
            {
                "cointegration_score": "0.85",
                "p_value": "0.03",
                "adx": "8",
                "ema_slope": "0",
                "volume_ratio": "1.1",
                "volatility": "0.01",
                "correlation": "0.9",
            }
        )
        self.assertEqual(mean_reversion.regime_type, "mean_reversion_favorable")
        self.assertEqual(mean_reversion.trend_regime, "no_trend")
        self.assertEqual(mean_reversion.stationarity_regime, "strong_stationary")
        self.assertEqual(mean_reversion.allowed_strategy_families, ["stat_arb", "hybrid_mean_reversion"])

        trend = classifier.classify_row(
            {
                "cointegration_score": "0.2",
                "p_value": "0.16",
                "adx": "31",
                "ema_slope": "0.02",
                "volume_ratio": "1.2",
                "volatility": "0.025",
                "correlation": "0.7",
            }
        )
        self.assertEqual(trend.regime_type, "trend_favorable")
        self.assertEqual(trend.trend_regime, "trend_up")
        self.assertEqual(trend.allowed_strategy_families, ["trend", "hybrid_trend"])

        breakout = classifier.classify_row(
            {
                "cointegration_score": "0.1",
                "p_value": "0.18",
                "adx": "10",
                "ema_slope": "0.02",
                "volume_ratio": "1.2",
                "volatility": "0.01",
                "correlation": "0.6",
            }
        )
        self.assertEqual(breakout.regime_type, "breakout_preparation")
        self.assertEqual(breakout.allowed_strategy_families, ["trend_shadow"])

    def test_liquidity_missing_is_unknown_but_does_not_force_crash(self) -> None:
        result = RegimeClassifier().classify_row(
            {
                "cointegration_score": "0.85",
                "p_value": "0.03",
                "adx": "8",
                "ema_slope": "0",
                "volatility": "0.01",
                "correlation": "0.9",
            }
        )

        self.assertEqual(result.liquidity_regime, "unknown")
        self.assertEqual(result.regime_type, "mean_reversion_favorable")

    def test_reporter_writes_requested_outputs_and_label_stats(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            dataset = root / "training_dataset.csv"
            fieldnames = [
                "timestamp",
                "symbol",
                "cointegration_score",
                "p_value",
                "zscore",
                "adx",
                "ema_slope",
                "volume_ratio",
                "volatility",
                "correlation",
                "future_spread_return_1h",
                "future_spread_return_4h",
            ]
            with dataset.open("w", encoding="utf-8", newline="") as file:
                writer = csv.DictWriter(file, fieldnames=fieldnames)
                writer.writeheader()
                writer.writerow(
                    {
                        "timestamp": "2026-06-28T00:00:00Z",
                        "symbol": "BTC/ETH",
                        "cointegration_score": "0.8",
                        "p_value": "0.04",
                        "zscore": "0.5",
                        "adx": "8",
                        "ema_slope": "0",
                        "volume_ratio": "1.1",
                        "volatility": "0.01",
                        "correlation": "0.9",
                        "future_spread_return_1h": "0.01",
                        "future_spread_return_4h": "0.02",
                    }
                )

            report = RegimeReporter(dataset, root / "regime.jsonl", root / "regime.md", root / "regime.json").run()

            self.assertEqual(report["status"], "ok")
            self.assertIn("regime_type_distribution", report)
            self.assertIn("volatility_regime_distribution", report)
            self.assertIn("stationarity_regime_distribution", report)
            self.assertIn("transition_risk_distribution", report)
            self.assertIn("future_spread_return_by_regime", report)
            self.assertTrue((root / "regime.jsonl").exists())
            self.assertTrue((root / "regime.md").exists())
            with dataset.open("r", encoding="utf-8", newline="") as file:
                rows = list(csv.DictReader(file))
            for field in REGIME_FIELDNAMES:
                self.assertIn(field, rows[0])
            jsonl_row = json.loads((root / "regime.jsonl").read_text(encoding="utf-8").splitlines()[0])
            self.assertIn("allowed_strategy_families", jsonl_row)

    def test_batch_stability_for_10000_samples(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            dataset = root / "training_dataset.csv"
            fieldnames = ["timestamp", "symbol", "cointegration_score", "p_value", "zscore", "adx", "ema_slope", "volume_ratio", "volatility", "correlation"]
            with dataset.open("w", encoding="utf-8", newline="") as file:
                writer = csv.DictWriter(file, fieldnames=fieldnames)
                writer.writeheader()
                for index in range(10000):
                    writer.writerow(
                        {
                            "timestamp": f"2026-06-28T00:{index % 60:02d}:00Z",
                            "symbol": "BTC/ETH",
                            "cointegration_score": "0.8",
                            "p_value": "0.04",
                            "zscore": "0.5",
                            "adx": "8",
                            "ema_slope": "0",
                            "volume_ratio": "1.1",
                            "volatility": "0.01",
                            "correlation": "0.9",
                        }
                    )

            report = RegimeReporter(dataset, root / "regime.jsonl", root / "regime.md", root / "regime.json").run()

            self.assertEqual(report["total_rows"], 10000)
            self.assertGreaterEqual(report["regime_coverage"], 0.95)
            self.assertLessEqual(report["unknown_rate"], 0.05)
            self.assertEqual(report["classification_exception_count"], 0)


if __name__ == "__main__":
    unittest.main()
