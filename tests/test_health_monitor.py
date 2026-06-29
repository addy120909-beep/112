from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from trading_system.live.health_monitor import (
    HealthCheckResult,
    HealthMonitor,
    RecoveryResult,
)


class FakeLogger:
    def __init__(self) -> None:
        self.events: list[tuple[str, dict[str, object]]] = []

    def write(self, event: str, **payload: object) -> None:
        self.events.append((event, payload))


class FakeNotifier:
    def __init__(self) -> None:
        self.messages: list[tuple[str, str]] = []

    def send(self, title: str, message: str) -> None:
        self.messages.append((title, message))


class HealthMonitorTest(unittest.TestCase):
    def test_recovery_success_turns_result_ok(self) -> None:
        logger = FakeLogger()
        notifier = FakeNotifier()
        monitor = HealthMonitor(interval_seconds=300, logger=logger, notifier=notifier)

        results = monitor.run(
            checks={
                "websocket": lambda: HealthCheckResult(
                    name="websocket",
                    ok=False,
                    message="stale",
                )
            },
            recoveries={"websocket": lambda: RecoveryResult(ok=True, message="restarted")},
            now=301,
        )

        self.assertTrue(results[0].ok)
        self.assertEqual(notifier.messages, [])
        self.assertIn("health_recovery_succeeded", [event for event, _ in logger.events])

    def test_recovery_failure_sends_notification(self) -> None:
        notifier = FakeNotifier()
        monitor = HealthMonitor(interval_seconds=300, notifier=notifier)

        results = monitor.run(
            checks={
                "balance": lambda: HealthCheckResult(
                    name="balance",
                    ok=False,
                    message="auth failed",
                )
            },
            recoveries={"balance": lambda: RecoveryResult(ok=False, message="still failed")},
            now=301,
        )

        self.assertFalse(results[0].ok)
        self.assertEqual(monitor.failed_recoveries, 1)
        self.assertEqual(len(notifier.messages), 1)
        self.assertIn("balance", notifier.messages[0][1])


if __name__ == "__main__":
    unittest.main()
