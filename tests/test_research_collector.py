from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from trading_system.research.database import MarketSnapshotDatabase, ResearchDatabase
from trading_system.research.okx_history_collector import OKXHistoryCollector


class EmptyOKXClient:
    def get_fills_history(self, **_: Any) -> dict[str, Any]:
        return {"code": "0", "data": []}

    def get_orders_history(self, **_: Any) -> dict[str, Any]:
        return {"code": "0", "data": []}

    def get_orders_history_archive(self, **_: Any) -> dict[str, Any]:
        return {"code": "0", "data": []}

    def get_positions_history(self, **_: Any) -> dict[str, Any]:
        return {"code": "0", "data": []}

    def get_account_bills(self, **_: Any) -> dict[str, Any]:
        return {"code": "0", "data": []}

    def get_account_bills_archive(self, **_: Any) -> dict[str, Any]:
        return {"code": "0", "data": []}

    def get_funding_rate_history(self, *_: Any, **__: Any) -> dict[str, Any]:
        return {"code": "0", "data": []}


class ResearchCollectorTest(unittest.TestCase):
    def test_database_schema_and_market_snapshot_schema(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            research_db = ResearchDatabase(Path(tmp) / "trade_memory.db")
            market_db = MarketSnapshotDatabase(Path(tmp) / "market_snapshot.db")
            self.assertTrue(research_db.db_path.exists())
            self.assertTrue(market_db.db_path.exists())

    def test_assemble_research_trade_from_fills(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            db = ResearchDatabase(Path(tmp) / "trade_memory.db")
            db.save_raw_records(
                "positions_history",
                [{"posId": "p1", "instId": "BTC-USDT-SWAP", "lever": "20", "uTime": "1000"}],
            )
            db.save_raw_records(
                "fills_history",
                [
                    {
                        "tradeId": "1",
                        "ordId": "open",
                        "instId": "BTC-USDT-SWAP",
                        "side": "buy",
                        "clOrdId": "opbtcusdt1000",
                        "fillPx": "100",
                        "fillSz": "2",
                        "fee": "-0.1",
                        "ts": "1000",
                    },
                    {
                        "tradeId": "2",
                        "ordId": "close",
                        "instId": "BTC-USDT-SWAP",
                        "side": "sell",
                        "clOrdId": "clbtcusdt61000",
                        "fillPx": "112",
                        "fillSz": "2",
                        "fee": "-0.1",
                        "fillPnl": "24",
                        "ts": "61000",
                    },
                ],
            )
            collector = OKXHistoryCollector(database=db, client=EmptyOKXClient())
            trades = collector.assemble_research_trades()
            written = db.save_research_trades(trades)
            rows = db.research_trades()

            self.assertEqual(written, 1)
            self.assertEqual(len(rows), 1)
            self.assertEqual(rows[0]["symbol"], "BTC-USDT-SWAP")
            self.assertEqual(rows[0]["direction"], "long")
            self.assertEqual(rows[0]["leverage"], 20)
            self.assertGreater(rows[0]["final_pnl"], 0)
            self.assertEqual(rows[0]["is_profitable"], 1)
            self.assertEqual(rows[0]["trade_source"], "strategy")

    def test_collect_all_empty_history_records_run(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            db = ResearchDatabase(Path(tmp) / "trade_memory.db")
            collector = OKXHistoryCollector(database=db, client=EmptyOKXClient())
            summary = collector.collect_all(max_pages=1, include_archive=False)

            self.assertEqual(summary.status, "ok")
            self.assertEqual(summary.records_collected, 0)


if __name__ == "__main__":
    unittest.main()
