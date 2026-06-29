from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from trading_system.live.performance_analysis import PerformanceAnalyzer
from trading_system.live.trade_journal import TradeJournal


class PerformanceAnalysisTest(unittest.TestCase):
    def test_analyzer_writes_report_with_suggestions(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            journal = TradeJournal(Path(tmp))
            journal.event("api_error", error="timeout")

            result = PerformanceAnalyzer(journal).analyze()

            self.assertTrue(result.anomalies)
            self.assertTrue(result.optimization_suggestions)
            self.assertTrue(result.bug_fix_proposals)
            reports = list((Path(tmp) / "reports").glob("交易表现分析_*.md"))
            self.assertEqual(len(reports), 1)
            self.assertIn("BUG修复方案", reports[0].read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
