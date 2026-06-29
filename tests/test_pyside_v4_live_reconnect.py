from __future__ import annotations

import json
import sys
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from trading_system.mission_control.v4_events.live_ws_client import ReadOnlyV4LiveWebSocketClient
from trading_system.mission_control.v4_events.live_ws_policy import OutboundMessageRejected, validate_outbound_message
from trading_system.mission_control.v4_events.live_ws_types import LiveWsConfig, LiveWsConnectionState


class LiveWsHeartbeatTest(unittest.TestCase):
    def test_heartbeat_timer_config_and_ping_allowed(self) -> None:
        socket = FakeSocket()
        timers = TimerFactory()
        client = ReadOnlyV4LiveWebSocketClient(
            config=LiveWsConfig(enabled=True, ping_interval_ms=2500),
            socket_factory=lambda: socket,
            timer_factory=timers.create,
        )

        client.connect()
        socket.connected.emit()

        heartbeat = timers.created[0]
        self.assertEqual(heartbeat.started_intervals[-1], 2500)
        heartbeat.fire()
        self.assertEqual(json.loads(socket.sent_messages[-1]), {"type": "PING"})
        self.assertEqual(client.diagnostics_snapshot().heartbeat_sent_count, 1)

    def test_forbidden_heartbeat_message_is_rejected_by_policy(self) -> None:
        with self.assertRaises(OutboundMessageRejected):
            validate_outbound_message({"type": "ORDER"})

    def test_pong_and_live_event_update_last_seen_at(self) -> None:
        socket = FakeSocket()
        timers = TimerFactory()
        client = ReadOnlyV4LiveWebSocketClient(
            config=LiveWsConfig(enabled=True),
            socket_factory=lambda: socket,
            timer_factory=timers.create,
        )
        client.connect()
        socket.connected.emit()
        connected_seen = client.diagnostics_snapshot().last_seen_at

        client._handle_text_message(json.dumps({"kind": "pong"}))
        pong_seen = client.diagnostics_snapshot().last_seen_at
        client._handle_text_message(json.dumps({"kind": "event", "event": _event("evt_seen", "AGENT_PROPOSAL")}))
        event_seen = client.diagnostics_snapshot().last_seen_at

        self.assertTrue(connected_seen)
        self.assertTrue(pong_seen)
        self.assertTrue(event_seen)
        self.assertEqual(client.diagnostics_snapshot().pong_received_count, 1)

    def test_pong_timeout_enters_stale(self) -> None:
        client = ReadOnlyV4LiveWebSocketClient(
            config=LiveWsConfig(enabled=True, pong_timeout_ms=10, stale_after_ms=1000),
            timer_factory=TimerFactory().create,
        )
        client._subscribed = True
        client._set_state(LiveWsConnectionState.SUBSCRIBED)
        client._last_seen_at = _past_ms(50)

        client._check_staleness()

        diagnostics = client.diagnostics_snapshot()
        self.assertEqual(diagnostics.state, LiveWsConnectionState.STALE)
        self.assertGreaterEqual(diagnostics.stale_count, 1)
        self.assertIn("pong timeout", diagnostics.degraded_reason)

    def test_stale_after_ms_enters_stale(self) -> None:
        client = ReadOnlyV4LiveWebSocketClient(
            config=LiveWsConfig(enabled=True, pong_timeout_ms=1000, stale_after_ms=10),
            timer_factory=TimerFactory().create,
        )
        client._subscribed = True
        client._set_state(LiveWsConnectionState.SUBSCRIBED)
        client._last_seen_at = _past_ms(50)

        client._check_staleness()

        self.assertEqual(client.diagnostics_snapshot().state, LiveWsConnectionState.STALE)

    def test_close_stops_heartbeat(self) -> None:
        socket = FakeSocket()
        timers = TimerFactory()
        client = ReadOnlyV4LiveWebSocketClient(
            config=LiveWsConfig(enabled=True, ping_interval_ms=100),
            socket_factory=lambda: socket,
            timer_factory=timers.create,
        )
        client.connect()
        socket.connected.emit()
        heartbeat = timers.created[0]

        client.close()

        self.assertTrue(heartbeat.stopped)
        self.assertEqual(client.state, LiveWsConnectionState.CLOSED)


class LiveWsReconnectTest(unittest.TestCase):
    def test_disconnected_enters_reconnecting_and_uses_backoff(self) -> None:
        socket = FakeSocket()
        timers = TimerFactory()
        client = ReadOnlyV4LiveWebSocketClient(
            config=LiveWsConfig(
                enabled=True,
                reconnect_initial_ms=1000,
                reconnect_max_ms=5000,
                reconnect_jitter_ms=0,
                reconnect_max_attempts=3,
            ),
            socket_factory=lambda: socket,
            timer_factory=timers.create,
        )
        client.connect()
        socket.connected.emit()

        socket.disconnected.emit()

        diagnostics = client.diagnostics_snapshot()
        self.assertEqual(diagnostics.state, LiveWsConnectionState.RECONNECTING)
        self.assertEqual(diagnostics.reconnect_attempts, 1)
        reconnect_timer = timers.created[-1]
        self.assertEqual(reconnect_timer.started_intervals[-1], 1000)
        reconnect_timer.fire()
        self.assertEqual(socket.opened_count, 2)

    def test_reconnect_delay_uses_jitter(self) -> None:
        client = ReadOnlyV4LiveWebSocketClient(
            config=LiveWsConfig(enabled=True, reconnect_initial_ms=100, reconnect_max_ms=1000, reconnect_jitter_ms=50)
        )

        with patch("trading_system.mission_control.v4_events.live_ws_client.random.randint", return_value=25):
            self.assertEqual(client._reconnect_delay_ms(2), 225)

    def test_reconnect_max_attempts_enters_degraded(self) -> None:
        client = ReadOnlyV4LiveWebSocketClient(
            config=LiveWsConfig(enabled=True, reconnect_max_attempts=1),
            timer_factory=TimerFactory().create,
        )

        client._schedule_reconnect("first")
        client._schedule_reconnect("second")

        diagnostics = client.diagnostics_snapshot()
        self.assertEqual(diagnostics.state, LiveWsConnectionState.DEGRADED)
        self.assertIn("exhausted", diagnostics.degraded_reason)

    def test_reconnect_success_resubscribes_and_counts_reconnect(self) -> None:
        socket = FakeSocket()
        timers = TimerFactory()
        client = ReadOnlyV4LiveWebSocketClient(
            config=LiveWsConfig(enabled=True, reconnect_initial_ms=50, reconnect_jitter_ms=0),
            socket_factory=lambda: socket,
            timer_factory=timers.create,
        )
        client.connect()
        socket.connected.emit()
        socket.disconnected.emit()

        socket.connected.emit()

        diagnostics = client.diagnostics_snapshot()
        self.assertEqual(diagnostics.state, LiveWsConnectionState.SUBSCRIBED)
        self.assertTrue(diagnostics.subscribed)
        self.assertEqual(diagnostics.reconnect_count, 1)
        self.assertEqual(json.loads(socket.sent_messages[-1])["type"], "SUBSCRIBE")

    def test_close_prevents_future_reconnect(self) -> None:
        socket = FakeSocket()
        timers = TimerFactory()
        client = ReadOnlyV4LiveWebSocketClient(
            config=LiveWsConfig(enabled=True),
            socket_factory=lambda: socket,
            timer_factory=timers.create,
        )
        client.connect()
        socket.connected.emit()
        client.close()

        socket.disconnected.emit()

        self.assertEqual(client.state, LiveWsConnectionState.CLOSED)
        self.assertLessEqual(len(timers.created), 1)

    def test_disabled_config_does_not_reconnect(self) -> None:
        timers = TimerFactory()
        client = ReadOnlyV4LiveWebSocketClient(config=LiveWsConfig(enabled=False), timer_factory=timers.create)

        client._schedule_reconnect("disabled")

        self.assertEqual(client.state, LiveWsConnectionState.DISABLED)
        self.assertEqual(timers.created, [])

    def test_reconnect_is_timer_driven_and_non_blocking(self) -> None:
        socket = FakeSocket()
        timers = TimerFactory()
        client = ReadOnlyV4LiveWebSocketClient(
            config=LiveWsConfig(enabled=True, reconnect_initial_ms=50, reconnect_jitter_ms=0),
            socket_factory=lambda: socket,
            timer_factory=timers.create,
        )
        client.connect()
        socket.connected.emit()

        socket.disconnected.emit()

        self.assertEqual(socket.opened_count, 1)
        timers.created[-1].fire()
        self.assertEqual(socket.opened_count, 2)


def _event(event_id: str, event_type: str) -> dict[str, object]:
    return {
        "id": event_id,
        "timestamp": "2026-06-29T05:00:00.000Z",
        "type": event_type,
        "source": "stage2d_reconnect_test",
        "payload": {"value": event_id, "proposal": {"action": "WAIT"}},
    }


def _past_ms(milliseconds: int) -> str:
    return (datetime.now(timezone.utc) - timedelta(milliseconds=milliseconds)).isoformat(timespec="milliseconds").replace(
        "+00:00",
        "Z",
    )


class FakeSignal:
    def __init__(self) -> None:
        self._callbacks: list[Any] = []

    def connect(self, callback: Any) -> None:
        self._callbacks.append(callback)

    def emit(self, *args: Any) -> None:
        for callback in list(self._callbacks):
            callback(*args)


class FakeTimer:
    def __init__(self) -> None:
        self.timeout = FakeSignal()
        self.started_intervals: list[int] = []
        self.stopped = False
        self.single_shot = False

    def start(self, interval: int) -> None:
        self.started_intervals.append(interval)
        self.stopped = False

    def stop(self) -> None:
        self.stopped = True

    def setSingleShot(self, value: bool) -> None:
        self.single_shot = value

    def fire(self) -> None:
        self.timeout.emit()


class TimerFactory:
    def __init__(self) -> None:
        self.created: list[FakeTimer] = []

    def create(self) -> FakeTimer:
        timer = FakeTimer()
        self.created.append(timer)
        return timer


class FakeSocket:
    def __init__(self) -> None:
        self.connected = FakeSignal()
        self.disconnected = FakeSignal()
        self.textMessageReceived = FakeSignal()
        self.errorOccurred = FakeSignal()
        self.opened_url = ""
        self.opened_count = 0
        self.sent_messages: list[str] = []
        self.closed = False

    def open(self, url: Any) -> None:
        self.opened_url = url.toString()
        self.opened_count += 1

    def sendTextMessage(self, message: str) -> None:
        self.sent_messages.append(message)

    def close(self) -> None:
        self.closed = True


if __name__ == "__main__":
    unittest.main()
