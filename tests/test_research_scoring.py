from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from trading_system.research.scoring import ResearchScorer


class ResearchScoringTest(unittest.TestCase):
    def test_requires_strategy_sample_before_live(self) -> None:
        score = ResearchScorer().score(
            [
                {"trade_source": "execution_test", "final_pnl": 10, "opened_at": "2026-06-26T00:00:00"},
                {"trade_source": "execution_test", "final_pnl": 8, "opened_at": "2026-06-26T00:01:00"},
            ]
        )

        self.assertEqual(score.strategy_trades, 0)
        self.assertEqual(score.decision, "继续模拟")

    def test_good_strategy_sample_can_request_small_live(self) -> None:
        trades = [
            {"trade_source": "strategy", "final_pnl": 10, "opened_at": f"2026-06-26T00:{index:02d}:00"}
            for index in range(17)
        ] + [
            {"trade_source": "strategy", "final_pnl": -2, "opened_at": f"2026-06-26T01:{index:02d}:00"}
            for index in range(3)
        ]

        score = ResearchScorer().score(trades)

        self.assertGreaterEqual(score.score, 80)
        self.assertEqual(score.decision, "可申请小资金实盘")


if __name__ == "__main__":
    unittest.main()
