from __future__ import annotations

import sys
import unittest
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from trading_system.execution.okx_client import OKXAuth, OKXClient, OKXClientConfig


class FakeTransport:
    def __init__(self) -> None:
        self.calls: list[dict[str, Any]] = []

    def request(
        self,
        method: str,
        url: str,
        headers: dict[str, str],
        body: str | None,
        timeout: float,
    ) -> dict[str, Any]:
        self.calls.append(
            {
                "method": method,
                "url": url,
                "headers": headers,
                "body": body,
                "timeout": timeout,
            }
        )
        return {"code": "0", "data": [{"ok": True}]}


class OKXClientTest(unittest.TestCase):
    def make_client(self) -> tuple[OKXClient, FakeTransport]:
        transport = FakeTransport()
        client = OKXClient(
            auth=OKXAuth(
                api_key="api-key",
                secret_key="secret-key",
                passphrase="passphrase",
            ),
            config=OKXClientConfig(
                base_url="https://www.okx.com",
                simulated_trading=True,
                max_retries=0,
            ),
            transport=transport,
        )
        return client, transport

    def test_private_request_has_signature_and_simulated_header(self) -> None:
        client, transport = self.make_client()
        client.get_balance("USDT")

        call = transport.calls[-1]
        self.assertEqual(call["method"], "GET")
        self.assertIn("/api/v5/account/balance?ccy=USDT", call["url"])
        self.assertEqual(call["headers"]["x-simulated-trading"], "1")
        self.assertEqual(call["headers"]["OK-ACCESS-KEY"], "api-key")
        self.assertIn("OK-ACCESS-SIGN", call["headers"])

    def test_account_config_request_is_private_and_simulated(self) -> None:
        client, transport = self.make_client()
        client.get_account_config()

        call = transport.calls[-1]
        self.assertEqual(call["method"], "GET")
        self.assertIn("/api/v5/account/config", call["url"])
        self.assertEqual(call["headers"]["x-simulated-trading"], "1")
        self.assertEqual(call["headers"]["OK-ACCESS-KEY"], "api-key")

    def test_public_market_requests_do_not_require_signature(self) -> None:
        client, transport = self.make_client()
        client.get_ticker("BTC-USDT-SWAP")

        call = transport.calls[-1]
        self.assertIn("/api/v5/market/ticker?instId=BTC-USDT-SWAP", call["url"])
        self.assertNotIn("OK-ACCESS-KEY", call["headers"])
        self.assertEqual(call["headers"]["x-simulated-trading"], "1")

    def test_place_order_payload(self) -> None:
        client, transport = self.make_client()
        client.place_order(
            inst_id="BTC-USDT-SWAP",
            side="buy",
            size="1",
            order_type="market",
            margin_mode="isolated",
            client_order_id="test001",
        )

        call = transport.calls[-1]
        self.assertEqual(call["method"], "POST")
        self.assertIn("/api/v5/trade/order", call["url"])
        self.assertEqual(
            call["body"],
            '{"instId":"BTC-USDT-SWAP","tdMode":"isolated","side":"buy","ordType":"market","sz":"1","clOrdId":"test001"}',
        )

    def test_close_position_payload(self) -> None:
        client, transport = self.make_client()
        client.close_position(
            inst_id="BTC-USDT-SWAP",
            margin_mode="isolated",
            client_order_id="close001",
        )

        call = transport.calls[-1]
        self.assertEqual(call["method"], "POST")
        self.assertIn("/api/v5/trade/close-position", call["url"])
        self.assertEqual(
            call["body"],
            '{"instId":"BTC-USDT-SWAP","mgnMode":"isolated","clOrdId":"close001"}',
        )

    def test_fills_and_bills_requests(self) -> None:
        client, transport = self.make_client()
        client.get_fills(inst_id="BTC-USDT-SWAP", order_id="ord001", limit=50)
        client.get_account_bills(limit=20)

        fills_call = transport.calls[-2]
        bills_call = transport.calls[-1]
        self.assertIn(
            "/api/v5/trade/fills?instType=SWAP&limit=50&instId=BTC-USDT-SWAP&ordId=ord001",
            fills_call["url"],
        )
        self.assertIn(
            "/api/v5/account/bills?instType=SWAP&ccy=USDT&limit=20",
            bills_call["url"],
        )

    def test_funding_rate_and_open_interest_requests(self) -> None:
        client, transport = self.make_client()
        client.get_funding_rate("BTC-USDT-SWAP")
        client.get_open_interest(inst_id="BTC-USDT-SWAP")

        funding_call = transport.calls[-2]
        oi_call = transport.calls[-1]
        self.assertIn("/api/v5/public/funding-rate?instId=BTC-USDT-SWAP", funding_call["url"])
        self.assertIn(
            "/api/v5/public/open-interest?instType=SWAP&instId=BTC-USDT-SWAP",
            oi_call["url"],
        )

    def test_history_requests(self) -> None:
        client, transport = self.make_client()
        client.get_fills_history(inst_id="BTC-USDT-SWAP", after="100", limit=50)
        client.get_orders_history(inst_id="BTC-USDT-SWAP", after="200", limit=50)
        client.get_orders_history_archive(inst_id="BTC-USDT-SWAP", after="300", limit=50)
        client.get_account_bills(after="400", limit=50)
        client.get_account_bills_archive(after="500", limit=50)
        client.get_positions_history(inst_id="BTC-USDT-SWAP", after="600", limit=50)
        client.get_funding_rate_history("BTC-USDT-SWAP", after="700", limit=50)
        client.get_liquidation_orders(inst_id="BTC-USDT-SWAP", after="800", limit=50)

        urls = [call["url"] for call in transport.calls[-8:]]
        self.assertIn("/api/v5/trade/fills-history?instType=SWAP&limit=50&instId=BTC-USDT-SWAP&after=100", urls[0])
        self.assertIn("/api/v5/trade/orders-history?instType=SWAP&limit=50&instId=BTC-USDT-SWAP&after=200", urls[1])
        self.assertIn("/api/v5/trade/orders-history-archive?instType=SWAP&limit=50&instId=BTC-USDT-SWAP&after=300", urls[2])
        self.assertIn("/api/v5/account/bills?instType=SWAP&ccy=USDT&limit=50&after=400", urls[3])
        self.assertIn("/api/v5/account/bills-archive?instType=SWAP&ccy=USDT&limit=50&after=500", urls[4])
        self.assertIn("/api/v5/account/positions-history?instType=SWAP&limit=50&instId=BTC-USDT-SWAP&after=600", urls[5])
        self.assertIn("/api/v5/public/funding-rate-history?instId=BTC-USDT-SWAP&limit=50&after=700", urls[6])
        self.assertIn("/api/v5/public/liquidation-orders?instType=SWAP&state=filled&limit=50&instId=BTC-USDT-SWAP&after=800", urls[7])

    def test_okx_error_check_allows_public_candle_rows(self) -> None:
        client, _transport = self.make_client()

        client._raise_for_okx_error(
            {
                "code": "0",
                "data": [["1710000000000", "1", "2", "1", "2", "100"]],
            }
        )


if __name__ == "__main__":
    unittest.main()
