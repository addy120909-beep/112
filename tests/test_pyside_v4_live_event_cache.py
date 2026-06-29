from __future__ import annotations

import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from trading_system.mission_control.v4_events.event_cache import V4LiveEventCache
from trading_system.mission_control.v4_events.live_ws_client import ReadOnlyV4LiveWebSocketClient
from trading_system.mission_control.v4_events.live_ws_types import LiveWsConfig
from trading_system.mission_control.v4_events.normalizer import normalize_event
from trading_system.mission_control.v4_events.types import (
    SOURCE_DEGRADED_CACHED,
    SOURCE_V4_LIVE_WS_EVENT,
    SOURCE_V4_REPLAY_EVENT,
    V4EventRecord,
)


class V4LiveEventCacheTest(unittest.TestCase):
    def test_replay_events_enter_cache_with_replay_label(self) -> None:
        cache = V4LiveEventCache(max_events=10)
        snapshot = cache.merge_replay([_record("evt_1", "DECISION_EVENT", SOURCE_V4_REPLAY_EVENT)])

        self.assertEqual(snapshot.source_status.label, SOURCE_V4_REPLAY_EVENT)
        self.assertEqual(snapshot.replay_count, 1)
        self.assertEqual(snapshot.events[0].source_label, SOURCE_V4_REPLAY_EVENT)

    def test_live_events_enter_cache_with_live_label(self) -> None:
        cache = V4LiveEventCache(max_events=10)
        snapshot = cache.merge_live([_record("evt_1", "AGENT_PROPOSAL", SOURCE_V4_REPLAY_EVENT)])

        self.assertEqual(snapshot.source_status.label, SOURCE_V4_LIVE_WS_EVENT)
        self.assertEqual(snapshot.live_count, 1)
        self.assertEqual(snapshot.events[0].source_label, SOURCE_V4_LIVE_WS_EVENT)

    def test_replay_and_live_dedupe_by_event_id_and_live_label_wins(self) -> None:
        cache = V4LiveEventCache(max_events=10)
        cache.merge_replay([_record("evt_same", "COUNCIL_VOTE", SOURCE_V4_REPLAY_EVENT)])
        snapshot = cache.merge_live([_record("evt_same", "COUNCIL_VOTE", SOURCE_V4_LIVE_WS_EVENT)])

        self.assertEqual(len(snapshot.events), 1)
        self.assertEqual(snapshot.deduped_count, 1)
        self.assertEqual(snapshot.events[0].source_label, SOURCE_V4_LIVE_WS_EVENT)

    def test_duplicate_live_event_dedupes(self) -> None:
        cache = V4LiveEventCache(max_events=10)
        cache.merge_live([_record("evt_same", "RISK_VETO", SOURCE_V4_LIVE_WS_EVENT)])
        snapshot = cache.merge_live([_record("evt_same", "RISK_VETO", SOURCE_V4_LIVE_WS_EVENT)])

        self.assertEqual(len(snapshot.events), 1)
        self.assertEqual(snapshot.live_count, 1)
        self.assertEqual(snapshot.deduped_count, 1)

    def test_max_events_discards_oldest(self) -> None:
        cache = V4LiveEventCache(max_events=2)
        cache.merge_live(
            [
                _record("evt_1", "AGENT_PROPOSAL", SOURCE_V4_LIVE_WS_EVENT),
                _record("evt_2", "COUNCIL_VOTE", SOURCE_V4_LIVE_WS_EVENT),
                _record("evt_3", "ARBITER_DECISION", SOURCE_V4_LIVE_WS_EVENT),
            ]
        )

        snapshot = cache.snapshot()

        self.assertEqual([event.event_id for event in snapshot.events], ["evt_2", "evt_3"])
        self.assertEqual(snapshot.max_events, 2)

    def test_degraded_snapshot_keeps_cached_events_with_degraded_label(self) -> None:
        cache = V4LiveEventCache(max_events=10)
        cache.merge_live([_record("evt_1", "COUNTERFACTUAL_EVENT", SOURCE_V4_LIVE_WS_EVENT)])

        snapshot = cache.degraded_snapshot()

        self.assertEqual(snapshot.source_status.label, SOURCE_DEGRADED_CACHED)
        self.assertFalse(snapshot.source_status.ok)
        self.assertEqual(len(snapshot.events), 1)

    def test_client_can_write_live_events_to_injected_cache_without_ui(self) -> None:
        cache = V4LiveEventCache(max_events=10)
        client = ReadOnlyV4LiveWebSocketClient(config=LiveWsConfig(enabled=True), event_cache=cache)

        client._handle_text_message(json.dumps({"kind": "event", "event": _event("evt_agent", "AGENT_PROPOSAL")}))

        snapshot = cache.snapshot()

        self.assertEqual(len(snapshot.events), 1)
        self.assertEqual(snapshot.events[0].event_type, "AGENT_PROPOSAL")
        self.assertEqual(snapshot.events[0].source_label, SOURCE_V4_LIVE_WS_EVENT)
        self.assertIsNotNone(client.cache_snapshot())

    def test_client_without_injected_cache_remains_diagnostics_only(self) -> None:
        client = ReadOnlyV4LiveWebSocketClient(config=LiveWsConfig(enabled=True))

        client._handle_text_message(json.dumps({"kind": "event", "event": _event("evt_agent", "AGENT_PROPOSAL")}))

        self.assertIsNone(client.cache_snapshot())
        self.assertEqual(client.recent_events()[0].event_type, "AGENT_PROPOSAL")


def _record(event_id: str, event_type: str, source_label: str) -> V4EventRecord:
    record = normalize_event(_event(event_id, event_type), source_label)
    assert record is not None
    return record


def _event(event_id: str, event_type: str) -> dict[str, object]:
    return {
        "id": event_id,
        "timestamp": "2026-06-29T01:00:00.000Z",
        "type": event_type,
        "source": "stage2b_test",
        "payload": {"value": event_id},
    }


if __name__ == "__main__":
    unittest.main()
