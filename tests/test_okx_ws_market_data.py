from __future__ import annotations

import unittest
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from trading_system.live.okx_ws_market_data import OKXWebSocketKlineService


class OKXWebSocketKlineServiceTest(unittest.TestCase):
    def test_subscribe_message_uses_okx_candle_channel(self) -> None:
        service = OKXWebSocketKlineService(bar="1m", limit=3)

        message = service._subscribe_message()

        self.assertEqual(message["op"], "subscribe")
        self.assertIn({"channel": "candle1m", "instId": "BTC-USDT-SWAP"}, message["args"])
        self.assertIn({"channel": "candle1m", "instId": "ETH-USDT-SWAP"}, message["args"])

    def test_handle_message_upserts_latest_candle(self) -> None:
        service = OKXWebSocketKlineService(bar="1m", limit=3)
        service._handle_message(
            """
            {
              "arg": {"channel": "candle1m", "instId": "BTC-USDT-SWAP"},
              "data": [["1710000000000", "100", "120", "90", "110", "12", "0", "0", "0"]]
            }
            """
        )
        service._handle_message(
            """
            {
              "arg": {"channel": "candle1m", "instId": "BTC-USDT-SWAP"},
              "data": [["1710000000000", "100", "125", "95", "115", "20", "0", "0", "0"]]
            }
            """
        )

        candles = service.snapshot()["BTC"]

        self.assertEqual(candles[-1].close, 115.0)
        self.assertEqual(candles[-1].volume, 20.0)


if __name__ == "__main__":
    unittest.main()
