from __future__ import annotations

import sqlite3
from contextlib import closing
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from trading_system.live.trade_memory import TradeMemory


class TradeMemoryTest(unittest.TestCase):
    def test_open_update_and_close_trade(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            db_path = Path(tmp) / "trade_memory.db"
            memory = TradeMemory(db_path)

            memory.open_trade(
                trade_id="t1",
                symbol="BTC-USDT-SWAP",
                direction="buy",
                leverage=20,
                entry_price=100,
                stop_loss_price=99,
                take_profit_price=105,
                signal_source="test",
                ema=101,
                ema20=101,
                ema60=98,
                rsi=60,
                atr=2,
                volume=1000,
                funding_rate=0.0001,
                oi_change=12,
            )
            memory.update_unrealized("t1", 3.5)
            memory.update_unrealized("t1", -1.2)
            memory.close_trade("t1", exit_price=104, final_pnl=4)

            trades = memory.list_trades()

            self.assertEqual(len(trades), 1)
            self.assertEqual(trades[0]["status"], "closed")
            self.assertEqual(trades[0]["symbol"], "BTC-USDT-SWAP")
            self.assertEqual(trades[0]["max_unrealized_profit"], 3.5)
            self.assertEqual(trades[0]["max_unrealized_loss"], -1.2)
            self.assertEqual(trades[0]["final_pnl"], 4)

            with closing(sqlite3.connect(db_path)) as connection:
                columns = {
                    row[1]
                    for row in connection.execute("PRAGMA table_info(trades)").fetchall()
                }
            self.assertIn("funding_rate", columns)
            self.assertIn("oi_change", columns)


if __name__ == "__main__":
    unittest.main()
