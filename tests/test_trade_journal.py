from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from trading_system.live.trade_journal import TradeJournal


class TradeJournalTest(unittest.TestCase):
    def test_stats_and_report(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            journal = TradeJournal(Path(tmp))
            journal.equity(1000)
            journal.equity(900)
            journal.equity(1100)
            journal.open_trade("t1", "BTC-USDT-SWAP", "buy", 100, 1, 20)
            journal.close_trade("BTC-USDT-SWAP", 110, "take_profit", fees=1, funding=-0.5)
            journal.open_trade("t2", "ETH-USDT-SWAP", "sell", 100, 1, 20)
            journal.close_trade("ETH-USDT-SWAP", 105, "stop_loss", fees=1, funding=0)

            stats = journal.stats()
            report = journal.write_report("日报")

            self.assertEqual(stats.trades, 2)
            self.assertEqual(stats.wins, 1)
            self.assertEqual(stats.losses, 1)
            self.assertGreater(stats.max_drawdown, 0)
            self.assertTrue(report.exists())
            self.assertIn("胜率", report.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
