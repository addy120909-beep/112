from __future__ import annotations

import csv
import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from trading_system.live.sampling_architecture import (  # noqa: E402
    DatasetBuilder,
    SamplingEngine,
    ShadowTradeEngine,
    SignalFeatures,
    TradeEngine,
    cointegration_score,
    structured_block_reasons,
)


class SamplingArchitectureTest(unittest.TestCase):
    def _features(self, **overrides: object) -> SignalFeatures:
        payload = {
            "timestamp": "2026-06-28T12:00:00Z",
            "symbol": "BTC/ETH",
            "spread": 0.01,
            "zscore": 0.7,
            "entry_z": 1.0,
            "p_value": 0.08,
            "cointegration_score": cointegration_score(0.08),
            "volatility": 0.012,
            "adx": 18.0,
            "ema_slope": 1.0,
            "volume_ratio": 0.8,
            "trend_detected": True,
            "trend_confirmed": False,
        }
        payload.update(overrides)
        return SignalFeatures(**payload)  # type: ignore[arg-type]

    def test_cointegration_score_is_continuous(self) -> None:
        self.assertAlmostEqual(cointegration_score(0.0), 1.0)
        self.assertAlmostEqual(cointegration_score(0.1), 0.5)
        self.assertAlmostEqual(cointegration_score(0.2), 0.0)
        self.assertAlmostEqual(cointegration_score(0.5), 0.0)

    def test_sampling_engine_records_near_miss_and_budget(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            engine = SamplingEngine(Path(tmp) / "budget.json", daily_budget=200)
            decision = engine.decide(self._features())

            self.assertFalse(decision.execution_allowed)
            self.assertTrue(decision.sample_required)
            self.assertIn("near_miss_zscore", decision.reasons)
            self.assertIn("borderline_cointegration_score", decision.reasons)
            self.assertIn("trend_detected_not_confirmed", decision.reasons)
            self.assertIn("daily_sampling_budget_not_met", decision.reasons)

    def test_trade_engine_keeps_strict_gate(self) -> None:
        allowed = TradeEngine().decide(self._features(p_value=0.02, cointegration_score=cointegration_score(0.02)), [])
        blocked = TradeEngine().decide(self._features(), [])

        self.assertTrue(allowed.execution_allowed)
        self.assertFalse(blocked.execution_allowed)
        self.assertIn("cointegration_score_not_trade_grade", blocked.reasons)

    def test_shadow_and_dataset_outputs_are_auditable(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            shadow_path = Path(tmp) / "shadow.jsonl"
            dataset_path = Path(tmp) / "dataset.csv"
            features = self._features()
            decision = SamplingEngine(Path(tmp) / "budget.json").decide(features)
            reasons = structured_block_reasons(["cointegration_filter_failed", "edge_less_than_0.35x_cost"])
            sample = ShadowTradeEngine(shadow_path).record("near_miss", features, decision, **reasons)
            DatasetBuilder(dataset_path).append(sample, source="unit_test")

            shadow_record = json.loads(shadow_path.read_text(encoding="utf-8").strip())
            self.assertFalse(shadow_record["execution_allowed"])
            self.assertEqual(shadow_record["future_return_1h"], None)

            with dataset_path.open("r", encoding="utf-8", newline="") as file:
                rows = list(csv.DictReader(file))
            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0]["trade"], "0")
            self.assertEqual(rows[0]["label_method"], "pending_future_return_fill")
            self.assertEqual(rows[0]["block_cointegration_filter_failed"], "1")
            self.assertEqual(rows[0]["block_edge_less_than_cost"], "1")

    def test_dedup_window_limits_duplicate_samples(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            engine = SamplingEngine(Path(tmp) / "budget.json", daily_budget=200, dedup_window_seconds=300)
            features = self._features()
            metadata = engine.enrich_sample(features, direction="long_btc_short_eth")

            allowed, reason = engine.should_record_sample(metadata, features.timestamp)
            self.assertTrue(allowed)
            self.assertEqual(reason, "")
            engine.record_sample_acceptance(metadata, features.timestamp)

            allowed, reason = engine.should_record_sample(metadata, features.timestamp)
            self.assertFalse(allowed)
            self.assertEqual(reason, "dedup_window")


if __name__ == "__main__":
    unittest.main()
