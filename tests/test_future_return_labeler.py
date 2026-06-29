from __future__ import annotations

import csv
import sys
import tempfile
import unittest
from datetime import UTC, datetime, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from dataset.future_return_labeler import FutureReturnLabeler, PricePoint  # noqa: E402


class FutureReturnLabelerTest(unittest.TestCase):
    def test_pending_when_future_data_is_missing(self) -> None:
        record = {
            "timestamp": "2026-06-28T12:00:00Z",
            "symbol": "BTC/ETH",
            "zscore": "1.0",
            "beta": "1.0",
            "label_status": "pending_future_return_fill",
        }
        updated = FutureReturnLabeler(price_points=[]).fill_record(record)

        self.assertEqual(updated["label_status"], "pending_future_return_fill")
        self.assertEqual(updated["label_error"], "future_price_data_missing")

    def test_fills_future_returns_when_prices_are_available(self) -> None:
        start = datetime(2026, 6, 28, 12, 0, tzinfo=UTC)
        points = [
            PricePoint(start, btc=100.0, eth=50.0),
            PricePoint(start + timedelta(minutes=15), btc=101.0, eth=50.5),
            PricePoint(start + timedelta(minutes=30), btc=102.0, eth=50.6),
            PricePoint(start + timedelta(hours=1), btc=103.0, eth=50.7),
            PricePoint(start + timedelta(hours=4), btc=104.0, eth=50.8),
        ]
        record = {
            "timestamp": start.isoformat(),
            "symbol": "BTC/ETH",
            "zscore": "-1.0",
            "beta": "1.0",
            "direction": "long_btc_short_eth",
            "label_status": "pending_future_return_fill",
        }

        updated = FutureReturnLabeler(price_points=points).fill_record(record)

        self.assertEqual(updated["label_status"], "filled")
        self.assertAlmostEqual(float(updated["future_return_1h"]), 0.03)
        self.assertNotEqual(updated["future_spread_return_4h"], "")

    def test_csv_is_upgraded_with_label_fields(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            dataset_path = Path(tmp) / "training_dataset.csv"
            shadow_path = Path(tmp) / "shadow.jsonl"
            with dataset_path.open("w", encoding="utf-8", newline="") as file:
                writer = csv.DictWriter(file, fieldnames=["timestamp", "symbol", "zscore", "beta"])
                writer.writeheader()
                writer.writerow({"timestamp": "2026-06-28T12:00:00Z", "symbol": "BTC/ETH", "zscore": "1", "beta": "1"})

            FutureReturnLabeler(shadow_path, dataset_path, price_points=[]).run()

            with dataset_path.open("r", encoding="utf-8", newline="") as file:
                rows = list(csv.DictReader(file))
            self.assertEqual(rows[0]["label_status"], "pending_future_return_fill")
            self.assertIn("future_return_15m", rows[0])


if __name__ == "__main__":
    unittest.main()
