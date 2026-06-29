from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from trading_system.mission_control.v4_events.event_cache import V4LiveEventCache
from trading_system.mission_control.v4_events.live_event_cache_bridge import ReadOnlyLiveEventCacheBridge
from trading_system.mission_control.v4_events.live_ws_client import ReadOnlyV4LiveWebSocketClient
from trading_system.mission_control.v4_events.live_ws_types import LiveWsConfig
from trading_system.mission_control.v4_events.normalizer import normalize_event
from trading_system.mission_control.v4_events.replay_client import ReplayFetchResult
from trading_system.mission_control.v4_events.types import (
    SOURCE_DEGRADED_CACHED,
    SOURCE_V4_LIVE_WS_EVENT,
    SOURCE_V4_REPLAY_EVENT,
    V4EventRecord,
)


class LiveEventCacheBridgeCacheTest(unittest.TestCase):
    def test_replay_event_writes_to_cache(self) -> None:
        cache = V4LiveEventCache(max_events=10)

        cache.merge_replay([_record("evt_replay", "DECISION_EVENT", SOURCE_V4_REPLAY_EVENT)])

        diagnostics = cache.diagnostics_snapshot()
        self.assertEqual(diagnostics.cache_size, 1)
        self.assertEqual(diagnostics.replay_ingested, 1)
        self.assertEqual(diagnostics.source_distribution[SOURCE_V4_REPLAY_EVENT], 1)

    def test_live_event_writes_to_cache(self) -> None:
        cache = V4LiveEventCache(max_events=10)

        cache.merge_live([_record("evt_live", "AGENT_PROPOSAL", SOURCE_V4_LIVE_WS_EVENT)])

        diagnostics = cache.diagnostics_snapshot()
        self.assertEqual(diagnostics.cache_size, 1)
        self.assertEqual(diagnostics.live_ingested, 1)
        self.assertEqual(diagnostics.source_distribution[SOURCE_V4_LIVE_WS_EVENT], 1)

    def test_replay_and_live_same_id_dedupe(self) -> None:
        cache = V4LiveEventCache(max_events=10)

        cache.merge_replay([_record("evt_same", "COUNCIL_VOTE", SOURCE_V4_REPLAY_EVENT)])
        cache.merge_live([_record("evt_same", "COUNCIL_VOTE", SOURCE_V4_LIVE_WS_EVENT)])

        snapshot = cache.snapshot()
        self.assertEqual(len(snapshot.events), 1)
        self.assertEqual(snapshot.diagnostics.deduped_count, 1)

    def test_live_event_updates_same_id_replay_source_label(self) -> None:
        cache = V4LiveEventCache(max_events=10)

        cache.merge_replay([_record("evt_same", "RISK_VETO", SOURCE_V4_REPLAY_EVENT)])
        snapshot = cache.merge_live([_record("evt_same", "RISK_VETO", SOURCE_V4_LIVE_WS_EVENT)])

        self.assertEqual(snapshot.events[0].source_label, SOURCE_V4_LIVE_WS_EVENT)

    def test_missing_event_id_generates_stable_local_id(self) -> None:
        cache = V4LiveEventCache(max_events=10)
        event = _record("", "ARBITER_DECISION", SOURCE_V4_LIVE_WS_EVENT)

        first = cache.merge_live([event]).events[0]
        second = cache.merge_live([event]).events[0]

        self.assertTrue(first.event_id.startswith("local:"))
        self.assertEqual(first.event_id, second.event_id)
        self.assertEqual(cache.diagnostics_snapshot().deduped_count, 1)

    def test_invalid_timestamp_uses_received_at(self) -> None:
        cache = V4LiveEventCache(max_events=10)
        event = V4EventRecord(
            event_id="evt_bad_time",
            timestamp="not-a-time",
            event_type="COUNTERFACTUAL_EVENT",
            source="stage2b_test",
            payload={},
            source_label=SOURCE_V4_LIVE_WS_EVENT,
        )

        snapshot = cache.merge_live([event], received_at="2026-06-29T02:00:00.000Z")

        self.assertEqual(snapshot.events[0].timestamp, "2026-06-29T02:00:00.000Z")

    def test_cache_max_size_enforced(self) -> None:
        cache = V4LiveEventCache(max_events=2)

        cache.merge_live(
            [
                _record("evt_1", "AGENT_PROPOSAL", SOURCE_V4_LIVE_WS_EVENT),
                _record("evt_2", "COUNCIL_VOTE", SOURCE_V4_LIVE_WS_EVENT),
                _record("evt_3", "RISK_VETO", SOURCE_V4_LIVE_WS_EVENT),
            ]
        )

        self.assertEqual([event.event_id for event in cache.snapshot().events], ["evt_2", "evt_3"])

    def test_distributions_and_diagnostics_are_correct(self) -> None:
        cache = V4LiveEventCache(max_events=10)

        cache.merge_replay([_record("evt_r", "DECISION_EVENT", SOURCE_V4_REPLAY_EVENT)])
        cache.merge_live(
            [
                _record("evt_l1", "AGENT_PROPOSAL", SOURCE_V4_LIVE_WS_EVENT),
                _record("evt_l2", "AGENT_PROPOSAL", SOURCE_V4_LIVE_WS_EVENT),
                _record("evt_unknown", "FUTURE_UNKNOWN", SOURCE_V4_LIVE_WS_EVENT),
                _record("evt_candidate", "EXECUTION_CANDIDATE", SOURCE_V4_LIVE_WS_EVENT),
            ]
        )

        diagnostics = cache.diagnostics_snapshot()
        self.assertEqual(diagnostics.cache_size, 5)
        self.assertEqual(diagnostics.total_ingested, 5)
        self.assertEqual(diagnostics.replay_ingested, 1)
        self.assertEqual(diagnostics.live_ingested, 4)
        self.assertEqual(diagnostics.unknown_count, 1)
        self.assertEqual(diagnostics.execution_audit_count, 1)
        self.assertEqual(diagnostics.source_distribution[SOURCE_V4_LIVE_WS_EVENT], 4)
        self.assertEqual(diagnostics.type_distribution["AGENT_PROPOSAL"], 2)


class LiveEventCacheBridgeTest(unittest.TestCase):
    def test_disabled_config_does_not_connect_websocket(self) -> None:
        client = FakeClient()
        bridge = ReadOnlyLiveEventCacheBridge(config=LiveWsConfig(enabled=False), client=client, initial_replay_sync=False)

        bridge.start()

        self.assertFalse(client.connected)
        self.assertFalse(bridge.diagnostics_snapshot().started)

    def test_live_event_enters_event_cache(self) -> None:
        bridge = ReadOnlyLiveEventCacheBridge(config=LiveWsConfig(enabled=False), initial_replay_sync=False)

        bridge.accept_live_event(_event("evt_agent", "AGENT_PROPOSAL"))

        self.assertEqual(bridge.diagnostics_snapshot().cache.cache_size, 1)

    def test_malformed_live_event_does_not_crash(self) -> None:
        bridge = ReadOnlyLiveEventCacheBridge(config=LiveWsConfig(enabled=False), initial_replay_sync=False)

        bridge.accept_live_event({"not": "an event envelope"})

        self.assertEqual(bridge.diagnostics_snapshot().cache.malformed_count, 1)

    def test_unknown_event_enters_diagnostics(self) -> None:
        bridge = ReadOnlyLiveEventCacheBridge(config=LiveWsConfig(enabled=False), initial_replay_sync=False)

        bridge.accept_live_event(_event("evt_unknown", "FUTURE_EVENT"))

        diagnostics = bridge.diagnostics_snapshot().cache
        self.assertEqual(diagnostics.unknown_count, 1)
        self.assertEqual(diagnostics.last_event_type, "UNKNOWN_EVENT")

    def test_expected_live_event_types_enter_cache(self) -> None:
        event_types = [
            "AGENT_PROPOSAL",
            "COUNCIL_VOTE",
            "RISK_VETO",
            "ARBITER_DECISION",
            "COUNTERFACTUAL_EVENT",
            "LEARNING_UPDATE",
            "MEMORY_WRITE",
            "AGENT_MEMORY_WRITE",
        ]
        bridge = ReadOnlyLiveEventCacheBridge(config=LiveWsConfig(enabled=False), initial_replay_sync=False)

        for index, event_type in enumerate(event_types):
            bridge.accept_live_event(_event(f"evt_{index}", event_type))

        diagnostics = bridge.diagnostics_snapshot().cache
        self.assertEqual(diagnostics.cache_size, len(event_types))
        for event_type in event_types:
            self.assertIn(event_type, diagnostics.type_distribution)

    def test_execution_events_are_audit_only_in_cache(self) -> None:
        bridge = ReadOnlyLiveEventCacheBridge(config=LiveWsConfig(enabled=False), initial_replay_sync=False)

        bridge.accept_live_event(_event("evt_candidate", "EXECUTION_CANDIDATE", {"approved_for_live": False, "shadow_mode": True}))
        bridge.accept_live_event(_event("evt_intent", "EXECUTION_INTENT", {"execution_allowed": False, "dry_run": True}))

        diagnostics = bridge.diagnostics_snapshot().cache
        self.assertEqual(diagnostics.execution_audit_count, 2)
        self.assertFalse(hasattr(bridge, "approve_execution"))

    def test_initial_replay_sync_enters_cache(self) -> None:
        bridge = ReadOnlyLiveEventCacheBridge(
            config=LiveWsConfig(enabled=False),
            replay_client=FakeReplayClient([_event("evt_replay", "DECISION_EVENT")]),
            initial_replay_sync=False,
        )

        bridge.initial_sync_replay()

        diagnostics = bridge.diagnostics_snapshot()
        self.assertTrue(diagnostics.replay_initial_sync_attempted)
        self.assertFalse(diagnostics.replay_initial_sync_failed)
        self.assertEqual(diagnostics.cache.replay_ingested, 1)

    def test_replay_failure_is_diagnostic_only(self) -> None:
        bridge = ReadOnlyLiveEventCacheBridge(
            config=LiveWsConfig(enabled=False),
            replay_client=FakeReplayClient([], error=RuntimeError("gateway down")),
            initial_replay_sync=False,
        )

        bridge.initial_sync_replay()

        diagnostics = bridge.diagnostics_snapshot()
        self.assertTrue(diagnostics.replay_initial_sync_failed)
        self.assertIn("gateway down", diagnostics.replay_error)


class LiveEventCacheBridgeSafetyTest(unittest.TestCase):
    def test_bridge_has_no_mutation_or_execution_public_api(self) -> None:
        bridge = ReadOnlyLiveEventCacheBridge(config=LiveWsConfig(enabled=False), initial_replay_sync=False)
        public_names = {name for name in dir(bridge) if not name.startswith("_")}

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

    def test_bridge_source_does_not_call_mutation_endpoints_or_okx(self) -> None:
        source = (ROOT / "src" / "trading_system" / "mission_control" / "v4_events" / "live_event_cache_bridge.py").read_text(
            encoding="utf-8"
        )
        lowered = source.lower()

        self.assertNotIn("urlopen", lowered)
        self.assertNotIn("/execute", lowered)
        self.assertNotIn("/orders", lowered)
        self.assertNotIn("/trade", lowered)
        self.assertNotIn("okx", lowered)
        self.assertNotIn("tradeengine", lowered)
        self.assertNotIn("missioncontrolviewmodel", lowered)
        self.assertNotIn("control_room", lowered)


def _record(event_id: str, event_type: str, source_label: str) -> V4EventRecord:
    record = normalize_event(_event(event_id, event_type), source_label)
    assert record is not None
    return record


def _event(event_id: str, event_type: str, payload: dict[str, Any] | None = None) -> dict[str, Any]:
    return {
        "id": event_id,
        "timestamp": "2026-06-29T02:00:00.000Z",
        "type": event_type,
        "source": "stage2b_bridge_test",
        "payload": payload or {"value": event_id},
    }


class FakeClient:
    def __init__(self) -> None:
        self.connected = False
        self.closed = False

    def connect(self) -> None:
        self.connected = True

    def close(self) -> None:
        self.closed = True


class FakeReplayClient:
    def __init__(self, events: list[dict[str, Any]], error: Exception | None = None) -> None:
        self.events = events
        self.error = error

    def fetch(self) -> ReplayFetchResult:
        if self.error is not None:
            raise self.error
        return ReplayFetchResult(events=self.events, endpoint="http://127.0.0.1:8787/replay")


if __name__ == "__main__":
    unittest.main()
