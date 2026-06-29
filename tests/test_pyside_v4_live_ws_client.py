from __future__ import annotations

import json
import os
import sys
import unittest
from pathlib import Path
from typing import Any
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from trading_system.mission_control.v4_events.live_ws_client import ReadOnlyV4LiveWebSocketClient
from trading_system.mission_control.v4_events.live_ws_policy import (
    OutboundMessageRejected,
    build_subscribe_message,
    is_allowed_outbound_message,
    validate_outbound_message,
)
from trading_system.mission_control.v4_events.live_ws_types import (
    DEFAULT_READ_ONLY_CHANNELS,
    LiveWsConfig,
    LiveWsConnectionState,
)


class LiveWsConfigTest(unittest.TestCase):
    def test_default_config_is_disabled(self) -> None:
        with patch.dict(os.environ, {}, clear=True):
            config = LiveWsConfig.from_env()

        self.assertFalse(config.enabled)
        self.assertEqual(config.ws_url, "ws://127.0.0.1:8787/ws")

    def test_env_can_enable_live_ws_explicitly(self) -> None:
        with patch.dict(os.environ, {"MISSION_CONTROL_ENABLE_V4_LIVE_WS": "1"}, clear=True):
            config = LiveWsConfig.from_env()

        self.assertTrue(config.enabled)

    def test_default_channels_are_read_only(self) -> None:
        config = LiveWsConfig()

        self.assertEqual(config.channels, DEFAULT_READ_ONLY_CHANNELS)
        self.assertNotIn("market", config.channels)
        self.assertNotIn("trade", config.channels)

    def test_unknown_channels_are_filtered_from_env(self) -> None:
        with patch.dict(
            os.environ,
            {"MISSION_CONTROL_V4_LIVE_CHANNELS": "agents,market,council,orders,learning"},
            clear=True,
        ):
            config = LiveWsConfig.from_env()

        self.assertEqual(config.channels, ["agents", "council", "learning"])

    def test_numeric_env_values_parse_safely(self) -> None:
        with patch.dict(
            os.environ,
            {
                "MISSION_CONTROL_V4_LIVE_MAX_EVENTS": "-5",
                "MISSION_CONTROL_V4_LIVE_FLUSH_MS": "not-a-number",
            },
            clear=True,
        ):
            config = LiveWsConfig.from_env()

        self.assertEqual(config.max_events, 1000)
        self.assertEqual(config.flush_ms, 500)


class LiveWsPolicyTest(unittest.TestCase):
    def test_allowed_outbound_messages(self) -> None:
        self.assertTrue(is_allowed_outbound_message({"type": "SUBSCRIBE", "channels": ["agents"]}))
        self.assertTrue(is_allowed_outbound_message({"type": "PING"}))
        self.assertTrue(is_allowed_outbound_message({"type": "PONG"}))
        self.assertTrue(is_allowed_outbound_message({"type": "CLOSE"}))

    def test_forbidden_outbound_messages_are_rejected(self) -> None:
        for message_type in [
            "ORDER",
            "TRADE",
            "EXECUTE",
            "APPROVE",
            "PROMOTE",
            "MUTATE",
            "LEARNING_UPDATE",
            "STRATEGY_UPDATE",
            "EXECUTION_CANDIDATE",
            "EXECUTION_INTENT",
        ]:
            with self.subTest(message_type=message_type):
                self.assertFalse(is_allowed_outbound_message({"type": message_type}))
                with self.assertRaises(OutboundMessageRejected):
                    validate_outbound_message({"type": message_type})

    def test_subscribe_rejects_unknown_channels(self) -> None:
        with self.assertRaises(OutboundMessageRejected):
            build_subscribe_message(["agents", "market"])


class ReadOnlyV4LiveWebSocketClientTest(unittest.TestCase):
    def test_disabled_config_does_not_connect(self) -> None:
        created = {"count": 0}

        def factory() -> FakeSocket:
            created["count"] += 1
            return FakeSocket()

        client = ReadOnlyV4LiveWebSocketClient(config=LiveWsConfig(enabled=False), socket_factory=factory)
        client.connect()

        self.assertEqual(client.state, LiveWsConnectionState.DISABLED)
        self.assertEqual(created["count"], 0)

    def test_enabled_connect_sends_read_only_subscribe(self) -> None:
        socket = FakeSocket()
        client = ReadOnlyV4LiveWebSocketClient(
            config=LiveWsConfig(enabled=True, ws_url="ws://127.0.0.1:8787/ws", channels=["agents", "council"]),
            socket_factory=lambda: socket,
        )
        client.connect()
        socket.connected.emit()

        self.assertEqual(socket.opened_url, "ws://127.0.0.1:8787/ws")
        self.assertEqual(json.loads(socket.sent_messages[0]), {"type": "SUBSCRIBE", "channels": ["agents", "council"]})
        self.assertEqual(client.state, LiveWsConnectionState.SUBSCRIBED)

    def test_malformed_inbound_json_does_not_crash(self) -> None:
        client = ReadOnlyV4LiveWebSocketClient(config=LiveWsConfig(enabled=True))

        client._handle_text_message("{bad json")

        diagnostics = client.diagnostics_snapshot()
        self.assertEqual(diagnostics.received_count, 1)
        self.assertEqual(diagnostics.malformed_count, 1)
        self.assertIn("malformed inbound JSON", diagnostics.last_error)

    def test_unknown_event_becomes_unknown_event(self) -> None:
        client = ReadOnlyV4LiveWebSocketClient(config=LiveWsConfig(enabled=True))

        client._handle_text_message(json.dumps({"kind": "event", "event": _event("evt_unknown", "FUTURE_EVENT", {})}))

        diagnostics = client.diagnostics_snapshot()
        self.assertEqual(diagnostics.normalized_count, 1)
        self.assertEqual(diagnostics.unknown_count, 1)
        self.assertEqual(diagnostics.last_event_type, "UNKNOWN_EVENT")
        self.assertEqual(client.recent_events()[-1].event_type, "UNKNOWN_EVENT")

    def test_known_live_events_normalize(self) -> None:
        cases = [
            ("AGENT_PROPOSAL", {"agent_id": "guardian", "proposal": {"action": "WAIT"}}),
            ("COUNCIL_VOTE", {"consensus_action": "WAIT", "consensus_score": 0.61}),
            ("RISK_VETO", {"vetoed": True, "reason": "risk high"}),
            ("ARBITER_DECISION", {"final_action": "WAIT", "confidence": 0.7}),
            ("COUNTERFACTUAL_EVENT", {"regretScore": 0.2}),
        ]
        for event_type, payload in cases:
            with self.subTest(event_type=event_type):
                client = ReadOnlyV4LiveWebSocketClient(config=LiveWsConfig(enabled=True))
                client._handle_text_message(json.dumps({"kind": "event", "event": _event(f"evt_{event_type}", event_type, payload)}))

                self.assertEqual(client.diagnostics_snapshot().last_event_type, event_type)
                self.assertEqual(client.recent_events()[-1].event_type, event_type)

    def test_execution_candidate_inbound_is_audit_only_record(self) -> None:
        client = ReadOnlyV4LiveWebSocketClient(config=LiveWsConfig(enabled=True))

        client._handle_text_message(
            json.dumps(
                {
                    "kind": "event",
                    "event": _event(
                        "evt_candidate",
                        "EXECUTION_CANDIDATE",
                        {"shadow_mode": True, "approved_for_live": False, "action": "BUY"},
                    ),
                }
            )
        )

        record = client.recent_events()[-1]
        self.assertEqual(record.event_type, "EXECUTION_CANDIDATE")
        self.assertTrue(record.payload["shadow_mode"])
        self.assertFalse(record.payload["approved_for_live"])
        self.assertFalse(hasattr(client, "approve_execution"))

    def test_execution_intent_inbound_is_audit_only_record(self) -> None:
        client = ReadOnlyV4LiveWebSocketClient(config=LiveWsConfig(enabled=True))

        client._handle_text_message(
            json.dumps(
                {
                    "kind": "event",
                    "event": _event(
                        "evt_intent",
                        "EXECUTION_INTENT",
                        {"dry_run": True, "execution_allowed": False, "approved_for_live": False},
                    ),
                }
            )
        )

        record = client.recent_events()[-1]
        self.assertEqual(record.event_type, "EXECUTION_INTENT")
        self.assertTrue(record.payload["dry_run"])
        self.assertFalse(record.payload["execution_allowed"])
        self.assertFalse(hasattr(client, "approve_execution"))

    def test_diagnostics_counters_update_for_mixed_messages(self) -> None:
        client = ReadOnlyV4LiveWebSocketClient(config=LiveWsConfig(enabled=True))

        client._handle_text_message("not-json")
        client._handle_text_message(json.dumps({"kind": "event", "event": _event("evt_agent", "AGENT_PROPOSAL", {})}))
        client._handle_text_message(json.dumps({"kind": "event", "event": _event("evt_unknown", "UNKNOWN_FUTURE", {})}))

        diagnostics = client.diagnostics_snapshot()
        self.assertEqual(diagnostics.received_count, 3)
        self.assertEqual(diagnostics.normalized_count, 2)
        self.assertEqual(diagnostics.malformed_count, 1)
        self.assertEqual(diagnostics.unknown_count, 1)

    def test_close_is_safe_when_socket_was_never_opened(self) -> None:
        client = ReadOnlyV4LiveWebSocketClient(config=LiveWsConfig(enabled=False))

        client.close()

        self.assertEqual(client.state, LiveWsConnectionState.CLOSED)


class LiveWsSafetyTest(unittest.TestCase):
    def test_client_has_no_mutation_or_execution_public_api(self) -> None:
        client = ReadOnlyV4LiveWebSocketClient(config=LiveWsConfig(enabled=False))
        public_names = {name for name in dir(client) if not name.startswith("_")}

        forbidden_public_api = {
            "send_json",
            "send",
            "publish_event",
            "post_events",
            "execute",
            "order",
            "trade",
            "approve_execution",
            "promote",
            "mutate",
        }
        self.assertTrue(forbidden_public_api.isdisjoint(public_names))

    def test_client_source_does_not_call_mutation_endpoints_or_okx(self) -> None:
        client_source = (ROOT / "src" / "trading_system" / "mission_control" / "v4_events" / "live_ws_client.py").read_text(
            encoding="utf-8"
        )
        policy_source = (ROOT / "src" / "trading_system" / "mission_control" / "v4_events" / "live_ws_policy.py").read_text(
            encoding="utf-8"
        )
        combined = f"{client_source}\n{policy_source}".lower()

        self.assertNotIn("post /events", combined)
        self.assertNotIn("urlopen", combined)
        self.assertNotIn("/execute", combined)
        self.assertNotIn("/orders", combined)
        self.assertNotIn("/trade", combined)
        self.assertNotIn("okx", combined)
        self.assertNotIn("tradeengine", combined)


def _event(event_id: str, event_type: str, payload: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": event_id,
        "timestamp": "2026-06-29T00:00:00.000Z",
        "type": event_type,
        "source": "stage2a_test",
        "payload": payload,
    }


class FakeSignal:
    def __init__(self) -> None:
        self._callbacks: list[Any] = []

    def connect(self, callback: Any) -> None:
        self._callbacks.append(callback)

    def emit(self, *args: Any) -> None:
        for callback in self._callbacks:
            callback(*args)


class FakeSocket:
    def __init__(self) -> None:
        self.connected = FakeSignal()
        self.disconnected = FakeSignal()
        self.textMessageReceived = FakeSignal()
        self.errorOccurred = FakeSignal()
        self.opened_url = ""
        self.sent_messages: list[str] = []
        self.closed = False

    def open(self, url: Any) -> None:
        self.opened_url = url.toString()

    def sendTextMessage(self, message: str) -> None:
        self.sent_messages.append(message)

    def close(self) -> None:
        self.closed = True


if __name__ == "__main__":
    unittest.main()
