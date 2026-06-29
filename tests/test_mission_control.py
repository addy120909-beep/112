from __future__ import annotations

import os
import sys
import unittest
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from trading_system.mission_control.data_reader import MissionControlReader


class MissionControlTest(unittest.TestCase):
    def test_snapshot_has_mission_control_data(self) -> None:
        snapshot = MissionControlReader().snapshot()

        self.assertIn(snapshot.top_status.ai_status, {"运行", "学习", "回测", "暂停", "异常"})
        self.assertTrue(snapshot.top_status.current_agent)
        self.assertTrue(snapshot.top_status.current_task)
        self.assertTrue(snapshot.overview.ai_confidence.endswith("%") or snapshot.overview.ai_confidence == "--")
        self.assertLessEqual(len(snapshot.brain_logs), 100)
        self.assertGreaterEqual(len(snapshot.positions), 1)
        self.assertGreaterEqual(len(snapshot.learning.recent_patterns), 1)
        self.assertTrue(snapshot.account_center.total_equity)
        self.assertTrue(snapshot.risk_center.today_risk_budget)
        self.assertTrue(snapshot.exception_center.api_exceptions)

    def test_exception_center_ignores_strategy_wait_reasons(self) -> None:
        reader = MissionControlReader()
        metrics = reader._exception_center(
            [
                {
                    "event": "dual_core_brain",
                    "why": "cointegration_filter_failed,engle_granger_failed,z_not_extreme",
                },
                {
                    "event": "dual_core_brain",
                    "why": "edge_less_than_0.5x_cost",
                },
                {
                    "event": "order_book_cost_failed",
                    "error": "Network error: timeout",
                },
                {
                    "event": "dual_core_pair_open_failed",
                    "error": "order rejected",
                },
            ]
        )

        self.assertEqual(metrics.api_exceptions, "1 次")
        self.assertEqual(metrics.trade_exceptions, "1 次")
        self.assertEqual(metrics.risk_exceptions, "0 次")

    def test_position_card_fields_translate_market_state(self) -> None:
        reader = MissionControlReader()
        positions = reader._positions(
            events=[
                {
                    "event": "dual_core_brain",
                    "mode": "stat_arb",
                    "why": "cointegration_filter_failed,z_not_extreme,edge_less_than_0.35x_cost",
                }
            ],
            live_positions=[],
            live_prices={"BTC-USDT-SWAP": 60000.0, "ETH-USDT-SWAP": 1600.0},
            live_markets={
                "BTC-USDT-SWAP": {
                    "price": 60000.0,
                    "open24h": 57000.0,
                    "sodUtc0": 59800.0,
                    "sodUtc8": 59000.0,
                    "ts": 1782630000000,
                    "source": "OKX mark price + ticker",
                },
                "ETH-USDT-SWAP": {
                    "price": 1600.0,
                    "open24h": 1700.0,
                    "sodUtc0": 1590.0,
                    "sodUtc8": 1620.0,
                    "ts": 1782630000000,
                    "source": "OKX mark price + ticker",
                },
            },
        )

        btc = positions[0]
        self.assertEqual(btc.symbol, "BTC-USDT-SWAP")
        self.assertEqual(btc.direction, "--")
        self.assertIn("无持仓", btc.plain_advice)
        self.assertEqual(btc.price_change_24h, "+0.33%")
        self.assertTrue(btc.price_updated_at)
        self.assertTrue(btc.price_age.endswith("前") or btc.price_age == "--")

    def test_active_position_uses_usdt_value_and_risk_score(self) -> None:
        reader = MissionControlReader()
        positions = reader._positions(
            events=[],
            live_positions=[
                {
                    "instId": "BTC-USDT-SWAP",
                    "pos": "0.02",
                    "posSide": "long",
                    "lever": "1",
                    "markPx": "60000",
                    "avgPx": "59900",
                    "upl": "0.02",
                    "margin": "12",
                    "liqPx": "0",
                }
            ],
            live_prices={"BTC-USDT-SWAP": 60000.0},
            live_markets={
                "BTC-USDT-SWAP": {
                    "price": 60000.0,
                    "open24h": 57000.0,
                    "sodUtc0": 59800.0,
                    "sodUtc8": 59000.0,
                    "ts": 1782630000000,
                    "source": "OKX mark price + ticker",
                }
            },
        )

        btc = positions[0]
        self.assertEqual(btc.quantity, "0.02")
        self.assertEqual(btc.position_value, "12.00 USDT")
        self.assertTrue(btc.risk_score.endswith("/100 分"))
        self.assertEqual(btc.price_change_24h, "+0.33%")

    def test_position_heartbeat_units_are_usdt(self) -> None:
        reader = MissionControlReader()
        log = reader._event_to_brain_log(
            {
                "event": "position_heartbeat",
                "strategy_version": "v3.1",
                "position": {
                    "mode": "stat_arb",
                    "zScore": "0.5",
                    "entryZ": "0.84",
                    "pnl": "-1.25",
                    "ageSeconds": "42",
                    "reasonCandidate": "继续持有",
                },
                "positions": [
                    {
                        "instId": "BTC-USDT-SWAP",
                        "posSide": "long",
                        "lever": "1",
                        "upl": "-0.12",
                        "liqPx": "59000",
                    }
                ],
            }
        )

        self.assertIn("PnL=-1.2500 USDT", log.detail)
        self.assertIn("浮盈亏=-0.1200 USDT", log.detail)
        self.assertIn("爆仓价=59,000.00", log.detail)

    def test_dual_core_brain_detail_uses_explicit_units(self) -> None:
        reader = MissionControlReader()
        trend_log = reader._event_to_brain_log(
            {
                "event": "dual_core_brain",
                "strategy_version": "v3.1",
                "mode": "trend_enhancement",
                "symbol": "BTC",
                "action": "WAIT",
                "mark_price": 60000,
                "ema20": 59900,
                "atr": 320,
                "adx": 18.5,
                "volume_ok": False,
                "four_hour_return": -0.0016,
            }
        )
        stat_log = reader._event_to_brain_log(
            {
                "event": "dual_core_brain",
                "strategy_version": "v3.1",
                "mode": "stat_arb",
                "action": "WAIT",
                "z_score": 0.72,
                "entry_z": 0.84,
                "stop_z": 3.1,
                "expected_edge_pct": 0.001,
                "expected_cost_pct": 0.0025,
                "cost_breakdown": {"fee": 0.002, "spread": 0.0001, "slippage": 0.0003, "funding": 0.0, "leg_risk": 0.0002},
                "why": "z_not_extreme",
            }
        )

        self.assertIn("标记价=60,000.00 USDT", trend_log.detail)
        self.assertIn("ATR=320.00 USDT", trend_log.detail)
        self.assertIn("4H=-0.16%", trend_log.detail)
        self.assertIn("预期收益率=+0.10%", stat_log.detail)
        self.assertIn("总成本率=+0.25%", stat_log.detail)

    def test_dual_core_position_opened_uses_usdt_notional(self) -> None:
        reader = MissionControlReader()
        log = reader._event_to_brain_log(
            {
                "event": "dual_core_position_opened",
                "strategy_version": "v3.1",
                "trade": {
                    "mode": "stat_arb",
                    "legs": [
                        {"inst_id": "BTC-USDT-SWAP", "side": "sell", "size": 0.02, "entry_mark": 60000, "leverage": 1},
                        {"inst_id": "ETH-USDT-SWAP", "side": "buy", "size": 0.06, "entry_mark": 1600, "leverage": 1},
                    ],
                },
                "reason": "ui_preview",
            }
        )

        self.assertIn("总名义金额=21.60 USDT", log.detail)
        self.assertIn("BTC-USDT-SWAP sell 名义金额=12.00 USDT", log.detail)
        self.assertIn("ETH-USDT-SWAP buy 名义金额=9.60 USDT", log.detail)

    def test_market_cache_survives_private_api_failure(self) -> None:
        class FakeClient:
            def get_ticker(self, inst_id: str) -> dict[str, Any]:
                return {
                    "data": [
                        {
                            "last": "60000" if "BTC" in inst_id else "1600",
                            "open24h": "59000",
                            "sodUtc0": "59800" if "BTC" in inst_id else "1590",
                            "sodUtc8": "59000",
                            "ts": "1782630000000",
                        }
                    ]
                }

            def get_mark_price(self, inst_id: str) -> dict[str, Any]:
                return {"data": [{"markPx": "60000" if "BTC" in inst_id else "1600", "ts": "1782630000000"}]}

            def get_balance(self, currency: str) -> dict[str, Any]:
                raise RuntimeError("private api down")

            def get_positions(self, inst_type: str) -> dict[str, Any]:
                return {"data": []}

        reader = MissionControlReader()
        reader._okx_client = FakeClient()  # type: ignore[assignment]
        reader._refresh_live_cache()

        cache = reader._live_cache
        self.assertIn("BTC-USDT-SWAP", cache["markets"])
        self.assertEqual(cache["prices"]["BTC-USDT-SWAP"], 60000.0)
        self.assertIn("private api down", reader._live_error)


if __name__ == "__main__":
    unittest.main()
