from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from trading_system.dashboard.log_reader import LogReader
from trading_system.dashboard.schemas import AccountSnapshot, PositionsResponse
from trading_system.dashboard.service import DashboardService
from trading_system.dashboard.time_utils import utc_now


class FakeProvider:
    def get_account(self) -> AccountSnapshot:
        return AccountSnapshot(
            status="ok",
            total_equity=1000,
            available_margin=500,
            unrealized_pnl=12,
            today_pnl=3,
            cumulative_pnl=50,
            updated_at=utc_now(),
        )

    def get_positions(self) -> PositionsResponse:
        return PositionsResponse(status="ok", positions=[], updated_at=utc_now())


class DashboardBackendTest(unittest.TestCase):
    def test_log_reader_reads_latest_jsonl(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            log_dir = Path(tmp)
            path = log_dir / "execution_events_20260101_000000.jsonl"
            path.write_text(
                json.dumps({"ts": "2026-01-01T00:00:00+00:00", "event": "open_order_sent"})
                + "\n",
                encoding="utf-8",
            )

            response = LogReader(log_dir).read_recent(limit=10)

            self.assertEqual(response.status, "ok")
            self.assertEqual(response.count, 1)
            self.assertEqual(response.logs[0].event, "open_order_sent")

    def test_service_snapshot_shape(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            service = DashboardService(
                provider=FakeProvider(),  # type: ignore[arg-type]
                log_reader=LogReader(Path(tmp)),
            )

            snapshot = service.snapshot()

            self.assertEqual(snapshot.account.status, "ok")
            self.assertEqual(snapshot.positions.status, "ok")
            self.assertEqual(snapshot.logs.status, "ok")

    def test_fastapi_routes_registered(self) -> None:
        from trading_system.dashboard.app import create_app

        app = create_app()
        paths = {route.path for route in app.routes if hasattr(route, "path")}

        self.assertIn("/api/account", paths)
        self.assertIn("/api/positions", paths)
        self.assertIn("/api/logs", paths)
        self.assertIn("/api/control", paths)
        self.assertIn("/ws/status", paths)
        self.assertIn("/dashboard", paths)


if __name__ == "__main__":
    unittest.main()
