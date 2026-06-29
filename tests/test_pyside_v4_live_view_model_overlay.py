from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from trading_system.mission_control.models import AccountCenterMetrics, MissionControlSnapshot, PositionRisk
from trading_system.mission_control.v4_events.event_cache import V4LiveEventCache
from trading_system.mission_control.v4_events.normalizer import normalize_event
from trading_system.mission_control.v4_events.types import (
    SOURCE_DEGRADED_CACHED,
    SOURCE_FALLBACK,
    SOURCE_LOCAL_EVENT_FILE,
    SOURCE_MISSING,
    SOURCE_V4_LIVE_WS_EVENT,
    SOURCE_V4_REPLAY_EVENT,
    V4EventRecord,
    V4SourceStatus,
)
from trading_system.mission_control.v4_events.view_mapper import map_events_to_overlay
from trading_system.mission_control.view_model import MissionControlViewModel


class LiveViewModelOverlayTest(unittest.TestCase):
    def test_live_event_cache_overlay_takes_priority_over_replay_overlay(self) -> None:
        cache = V4LiveEventCache(max_events=10)
        cache.merge_replay([_record("evt_same", "COUNCIL_VOTE", SOURCE_V4_REPLAY_EVENT, {"consensus_action": "WAIT"})])
        snapshot = cache.merge_live(
            [
                _record("evt_same", "COUNCIL_VOTE", SOURCE_V4_LIVE_WS_EVENT, {"consensus_action": "BUY"}),
                _arbiter("evt_arbiter", SOURCE_V4_LIVE_WS_EVENT),
            ]
        )

        model = _model_from_cache(snapshot.events, snapshot.source_status)

        self.assertIn(SOURCE_V4_LIVE_WS_EVENT, model.online_status)
        self.assertIn(SOURCE_V4_LIVE_WS_EVENT, model.council.status)
        self.assertIn("Arbiter WAIT", model.council.status)

    def test_replay_overlay_takes_priority_over_local_file_fallback(self) -> None:
        replay = _model_from_cache(
            [_arbiter("evt_replay", SOURCE_V4_REPLAY_EVENT)],
            V4SourceStatus(SOURCE_V4_REPLAY_EVENT, True, "replay ok", 1),
        )

        self.assertIn(SOURCE_V4_REPLAY_EVENT, replay.online_status)
        self.assertNotIn(SOURCE_LOCAL_EVENT_FILE, replay.online_status)

    def test_local_file_fallback_does_not_masquerade_as_live(self) -> None:
        model = _model_from_cache(
            [_record("evt_local", "EXECUTION_INTENT", SOURCE_LOCAL_EVENT_FILE, {"dry_run": True, "execution_allowed": False})],
            V4SourceStatus(SOURCE_LOCAL_EVENT_FILE, True, "local audit file", 1),
        )

        self.assertIn(SOURCE_LOCAL_EVENT_FILE, model.online_status)
        self.assertNotIn(SOURCE_V4_LIVE_WS_EVENT, model.online_status)
        self.assertEqual(model.narrative.action, "AUDIT_ONLY")

    def test_degraded_cached_status_is_visible(self) -> None:
        cache = V4LiveEventCache(max_events=10)
        cache.merge_live([_arbiter("evt_live", SOURCE_V4_LIVE_WS_EVENT)])

        model = _model_from_cache(cache.degraded_snapshot().events, cache.degraded_snapshot().source_status)

        self.assertIn(SOURCE_DEGRADED_CACHED, model.online_status)
        self.assertIn(SOURCE_DEGRADED_CACHED, model.council.status)

    def test_missing_live_data_does_not_crash_view_model(self) -> None:
        model = MissionControlViewModel.from_snapshot(MissionControlSnapshot()).with_v4_overlay(
            map_events_to_overlay([], V4SourceStatus(SOURCE_MISSING, False, "no live data"))
        )

        self.assertIn(SOURCE_MISSING, model.online_status)
        self.assertFalse(model.council.active)

    def test_panels_receive_live_event_derived_view_model_fields(self) -> None:
        events = [
            _record("evt_proposal", "AGENT_PROPOSAL", SOURCE_V4_LIVE_WS_EVENT, {"agent_id": "guardian", "proposal": {"action": "WAIT", "confidence": 0.55}}),
            _record("evt_counter", "COUNTERFACTUAL_EVENT", SOURCE_V4_LIVE_WS_EVENT, {"baseDecisionAction": "WAIT", "ifTrade": {"expectedOutcome": "bad fill"}, "ifWait": {"expectedOutcome": "more evidence"}, "regretScore": 0.22}),
            _record("evt_decision", "DECISION_EVENT", SOURCE_V4_LIVE_WS_EVENT, {"action": "WAIT", "confidence": 0.7, "reasoning": "observe only"}),
            _record("evt_mind", "MIND_STATE_UPDATE", SOURCE_V4_LIVE_WS_EVENT, {"state": "CAUTIOUS", "confidence": 0.6, "reasoning": "risk elevated"}),
            _record("evt_learning", "LEARNING_UPDATE", SOURCE_V4_LIVE_WS_EVENT, {"trajectoryId": "t1", "reward": {"finalScore": 0.41}, "shadowMode": True}),
            _record("evt_version", "STRATEGY_VERSION_EVENT", SOURCE_V4_LIVE_WS_EVENT, {"version": "v4-shadow", "reason": "display only", "approved_for_live": False}),
            _record("evt_promotion", "PROMOTION_GATE_EVENT", SOURCE_V4_LIVE_WS_EVENT, {"version": "v4-shadow", "approved": False, "reason": "not enough samples"}),
            _record("evt_veto", "RISK_VETO", SOURCE_V4_LIVE_WS_EVENT, {"vetoed": True, "reason": "drawdown"}),
            _record("evt_candidate", "EXECUTION_CANDIDATE", SOURCE_V4_LIVE_WS_EVENT, {"action": "BUY", "symbol": "BTC-USDT-SWAP", "shadow_mode": True, "approved_for_live": False}),
            _record("evt_intent", "EXECUTION_INTENT", SOURCE_V4_LIVE_WS_EVENT, {"action": "BUY", "symbol": "BTC-USDT-SWAP", "dry_run": True, "execution_allowed": False, "approved_for_live": False}),
        ]

        model = _model_from_cache(events, V4SourceStatus(SOURCE_V4_LIVE_WS_EVENT, True, "live cache", len(events)))

        self.assertIn(SOURCE_V4_LIVE_WS_EVENT, model.council.status)
        self.assertIn(SOURCE_V4_LIVE_WS_EVENT, model.counterfactual.source)
        self.assertTrue(any(SOURCE_V4_LIVE_WS_EVENT in item.body for item in model.episodes))
        self.assertTrue(any(SOURCE_V4_LIVE_WS_EVENT in item.detail for item in model.timeline))
        self.assertTrue(any(SOURCE_V4_LIVE_WS_EVENT in item for item in model.learning.patterns + model.learning.versions + model.learning.suggestions))
        self.assertTrue(any(item.label in {"RISK_VETO", "EXECUTION_CANDIDATE"} for item in model.risk.metrics))
        self.assertIn("audit-only", model.council.dry_run_note)
        self.assertTrue(any("audit-only" in item.detail for item in model.timeline))

    def test_python_position_and_account_fields_are_not_overwritten_by_overlay(self) -> None:
        snapshot = MissionControlSnapshot(
            account_center=AccountCenterMetrics(total_equity="12345 USDT", today_pnl="+12 USDT"),
            positions=[
                PositionRisk(
                    symbol="BTC-USDT-SWAP",
                    direction="LONG",
                    leverage="2x",
                    current_price="65000",
                    position_value="1000 USDT",
                    data_source="REAL_PYTHON_SNAPSHOT",
                )
            ],
        )
        overlay = map_events_to_overlay(
            [_arbiter("evt_live", SOURCE_V4_LIVE_WS_EVENT)],
            V4SourceStatus(SOURCE_V4_LIVE_WS_EVENT, True, "live cache", 1),
        )

        model = MissionControlViewModel.from_snapshot(snapshot).with_v4_overlay(overlay)

        self.assertEqual(model.positions[0].current_price, "65000")
        self.assertEqual(model.positions[0].position_value, "1000 USDT")
        self.assertEqual(model.risk.metrics[0].value, "12345 USDT")

    def test_fallback_source_label_is_visible_and_not_live(self) -> None:
        model = _model_from_cache(
            [_record("evt_fallback", "DECISION_EVENT", SOURCE_FALLBACK, {"action": "WAIT"})],
            V4SourceStatus(SOURCE_FALLBACK, False, "cached fallback", 1),
        )

        self.assertIn(SOURCE_FALLBACK, model.online_status)
        self.assertNotIn(SOURCE_V4_LIVE_WS_EVENT, model.online_status)


def _model_from_cache(events: list[V4EventRecord], status: V4SourceStatus) -> MissionControlViewModel:
    return MissionControlViewModel.from_snapshot(MissionControlSnapshot()).with_v4_overlay(map_events_to_overlay(events, status))


def _arbiter(event_id: str, source_label: str) -> V4EventRecord:
    return _record(
        event_id,
        "ARBITER_DECISION",
        source_label,
        {
            "final_action": "WAIT",
            "symbol": "BTC-USDT-SWAP",
            "confidence": 0.72,
            "council_consensus": 0.61,
            "internal_conflict": 0.25,
            "arbiter_reasoning": "observation only",
            "winning_agents": ["guardian"],
            "dissenting_agents": ["scout"],
            "risk_vetoed": False,
            "execution_candidate": False,
        },
    )


def _record(event_id: str, event_type: str, source_label: str, payload: dict[str, object]) -> V4EventRecord:
    record = normalize_event(
        {
            "id": event_id,
            "timestamp": "2026-06-29T03:00:00.000Z",
            "type": event_type,
            "source": "stage2c_test",
            "payload": payload,
        },
        source_label,
    )
    assert record is not None
    return record


if __name__ == "__main__":
    unittest.main()
