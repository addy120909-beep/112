from __future__ import annotations

import json
import os
import sys
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from trading_system.mission_control.models import MissionControlSnapshot
from trading_system.mission_control.v4_events.adapter import V4ReplayAdapter
from trading_system.mission_control.v4_events.event_cache import V4EventCache
from trading_system.mission_control.v4_events.normalizer import normalize_event
from trading_system.mission_control.v4_events.replay_client import ReplayClient, ReplayFetchResult
from trading_system.mission_control.v4_events.types import (
    SOURCE_FALLBACK,
    SOURCE_LOCAL_EVENT_FILE,
    SOURCE_MISSING,
    SOURCE_V4_REPLAY_EVENT,
    V4MissionOverlay,
)
from trading_system.mission_control.v4_events.view_mapper import map_events_to_overlay
from trading_system.mission_control.view_model import MissionControlViewModel


class FakeReplayClient:
    def __init__(self, events: list[dict[str, Any]] | None = None, error: Exception | None = None) -> None:
        self.events = events or []
        self.error = error

    def fetch(self) -> ReplayFetchResult:
        if self.error is not None:
            raise self.error
        return ReplayFetchResult(events=self.events, endpoint="http://127.0.0.1:8787/replay")


class PySideV4ReplayAdapterTest(unittest.TestCase):
    def test_replay_client_uses_get_replay_and_no_mutation_endpoints(self) -> None:
        calls: list[tuple[str, str]] = []

        def fake_urlopen(request: Any, timeout: float) -> FakeHttpResponse:
            calls.append((request.full_url, request.get_method()))
            return FakeHttpResponse(json.dumps({"events": []}).encode("utf-8"))

        with patch.dict(os.environ, {"MISSION_CONTROL_V4_REPLAY_URL": "http://127.0.0.1:8787/replay"}, clear=False):
            with patch("trading_system.mission_control.v4_events.replay_client.urlopen", fake_urlopen):
                result = ReplayClient(timeout_seconds=0.01).fetch()

        self.assertEqual(result.events, [])
        self.assertEqual(calls, [("http://127.0.0.1:8787/replay", "GET")])
        requested_url = calls[0][0]
        self.assertNotIn("/events", requested_url)
        self.assertNotIn("/execute", requested_url)
        self.assertNotIn("/orders", requested_url)
        self.assertNotIn("/trade", requested_url)

    def test_replay_client_derives_replay_from_v4_gateway_url(self) -> None:
        with patch.dict(
            os.environ,
            {
                "V4_GATEWAY_URL": "http://127.0.0.1:19191/events",
            },
            clear=True,
        ):
            self.assertEqual(ReplayClient().endpoint, "http://127.0.0.1:19191/replay")

    def test_replay_events_map_to_council_and_counterfactual_overlay(self) -> None:
        adapter = V4ReplayAdapter(
            client=FakeReplayClient(
                [
                    _event(
                        "evt_counter",
                        "COUNTERFACTUAL_EVENT",
                        "counterfactual_engine",
                        {
                            "baseDecisionAction": "WAIT",
                            "ifTrade": {"expectedOutcome": "Possible noisy fill", "riskDelta": 0.2},
                            "ifWait": {"expectedOutcome": "More samples", "riskDelta": -0.1},
                            "regretScore": 0.12,
                            "conclusion": "Waiting remains safer.",
                        },
                    ),
                    _event(
                        "evt_arbiter",
                        "ARBITER_DECISION",
                        "chief_arbiter",
                        {
                            "decision_id": "decision_1",
                            "timestamp": 1782654036536,
                            "final_action": "WAIT",
                            "symbol": "BTC-USDT-SWAP",
                            "confidence": 0.76,
                            "council_consensus": 0.68,
                            "internal_conflict": 0.31,
                            "risk_vetoed": False,
                            "arbiter_reasoning": "Consensus is not strong enough for execution.",
                            "winning_agents": ["ConservativeGuardian"],
                            "dissenting_agents": ["MomentumScout"],
                            "execution_candidate": False,
                        },
                    ),
                ]
            ),
            ttl_seconds=0,
        )

        overlay = adapter.overlay()

        self.assertEqual(overlay.source_status.label, SOURCE_V4_REPLAY_EVENT)
        self.assertIsNotNone(overlay.council)
        self.assertIn("Arbiter WAIT", overlay.council.status)
        self.assertIn("audit-only", overlay.council.dry_run_note)
        self.assertIn("Winning=ConservativeGuardian", overlay.council.summary)
        self.assertIn("Dissenting=MomentumScout", overlay.council.summary)
        self.assertIsNotNone(overlay.counterfactual)
        self.assertEqual(overlay.counterfactual.regret_score, "0.12")
        self.assertIn("actual=WAIT", overlay.counterfactual.if_trade)

    def test_gateway_failure_uses_local_stage1_audit_file(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            root = Path(temp_dir)
            event_dir = root / "reports" / "council_execution" / "stage1_replay_test"
            event_dir.mkdir(parents=True)
            event_file = event_dir / "dry_run_intents.jsonl"
            event_file.write_text(
                json.dumps(
                    {
                        "intent_id": "dry_intent_1",
                        "candidate_id": "candidate_1",
                        "decision_id": "decision_1",
                        "created_at": "2026-06-28T13:40:36.536Z",
                        "stage": "stage_1_dry_run",
                        "mode": "dry_run",
                        "symbol": "ETH-USDT-SWAP",
                        "action": "BUY",
                        "dry_run": True,
                        "execution_allowed": False,
                        "approved_for_live": False,
                        "status": "recorded_dry_run",
                        "risk_controls": {
                            "okx_call_allowed": False,
                            "trade_engine_call_allowed": False,
                        },
                    },
                    ensure_ascii=False,
                )
                + "\n",
                encoding="utf-8",
            )
            adapter = V4ReplayAdapter(
                project_root=root,
                client=FakeReplayClient(error=RuntimeError("gateway down")),
                ttl_seconds=0,
            )

            overlay = adapter.overlay()

            self.assertEqual(overlay.source_status.label, SOURCE_LOCAL_EVENT_FILE)
            self.assertIsNotNone(overlay.narrative)
            self.assertEqual(overlay.narrative.action, "AUDIT_ONLY")
            self.assertIsNotNone(overlay.council)
            self.assertIn("execution_allowed=false", overlay.council.dry_run_note)
            self.assertIn("OKX calls allowed=False", overlay.council.risk_note)

    def test_execution_candidate_is_displayed_as_audit_only(self) -> None:
        record = normalize_event(
            _event(
                "evt_candidate",
                "EXECUTION_CANDIDATE",
                "chief_arbiter",
                {
                    "candidate_id": "candidate_1",
                    "decision_id": "decision_1",
                    "timestamp": 1782654036536,
                    "symbol": "BTC-USDT-SWAP",
                    "action": "BUY",
                    "shadow_mode": True,
                    "approved_for_live": False,
                    "validation_status": "blocked_shadow_mode",
                    "required_gates": ["RiskSentinel", "SafePromotionGate"],
                    "reason": "Shadow only.",
                },
            ),
            SOURCE_V4_REPLAY_EVENT,
        )
        self.assertIsNotNone(record)

        overlay = map_events_to_overlay([record], record and overlay_status())

        self.assertIsNotNone(overlay.narrative)
        self.assertEqual(overlay.narrative.action, "AUDIT_ONLY")
        self.assertIsNotNone(overlay.council)
        self.assertIn("observation-only", overlay.council.dry_run_note)
        self.assertIn("approved_for_live=false", overlay.timeline[0].detail)

    def test_execution_intent_is_displayed_as_audit_only(self) -> None:
        adapter = V4ReplayAdapter(
            client=FakeReplayClient(
                [
                    _event(
                        "evt_intent",
                        "EXECUTION_INTENT",
                        "council_execution_bridge",
                        {
                            "intent_id": "dry_intent_1",
                            "candidate_id": "candidate_1",
                            "decision_id": "decision_1",
                            "created_at": "2026-06-28T13:40:36.536Z",
                            "candidate_timestamp": 1782654036536,
                            "stage": "stage_1_dry_run",
                            "mode": "dry_run",
                            "symbol": "BTC-USDT-SWAP",
                            "action": "BUY",
                            "dry_run": True,
                            "execution_allowed": False,
                            "approved_for_live": False,
                            "status": "recorded_dry_run",
                            "gate_results": [],
                            "risk_controls": {
                                "okx_call_allowed": False,
                                "trade_engine_call_allowed": False,
                            },
                        },
                    )
                ]
            ),
            ttl_seconds=0,
        )

        overlay = adapter.overlay()

        self.assertEqual(overlay.narrative.action, "AUDIT_ONLY")
        self.assertIsNotNone(overlay.council)
        self.assertIn("dry_run=true", overlay.council.dry_run_note)
        self.assertIn("execution_allowed=false", overlay.council.dry_run_note)
        self.assertIn("approved_for_live=false", overlay.council.dry_run_note)

    def test_malformed_replay_event_does_not_crash_overlay(self) -> None:
        adapter = V4ReplayAdapter(
            client=FakeReplayClient(
                [
                    {"not": "an envelope"},
                    {"id": "bad_payload", "timestamp": "now", "type": "AGENT_PROPOSAL", "source": "agent_runtime", "payload": "bad"},
                ]
            ),
            ttl_seconds=0,
        )

        overlay = adapter.overlay()

        self.assertEqual(overlay.source_status.label, SOURCE_V4_REPLAY_EVENT)
        self.assertIsNotNone(overlay.council)
        self.assertIn("observation-only", overlay.council.dry_run_note)

    def test_unknown_event_is_mapped_to_unknown_event(self) -> None:
        record = normalize_event(
            _event("evt_unknown", "FUTURE_UNKNOWN", "system", {"value": 1}),
            SOURCE_V4_REPLAY_EVENT,
        )

        self.assertIsNotNone(record)
        self.assertEqual(record.event_type, "UNKNOWN_EVENT")
        self.assertEqual(record.payload["originalType"], "FUTURE_UNKNOWN")

    def test_event_cache_dedupes_events(self) -> None:
        record = normalize_event(
            _event("evt_duplicate", "DECISION_EVENT", "decision_engine", {"action": "WAIT", "confidence": 0.4}),
            SOURCE_V4_REPLAY_EVENT,
        )
        self.assertIsNotNone(record)
        overlay = V4EventCache().update(
            V4MissionOverlay(
                source_status=overlay_status(),
                events=[record, record],
            )
        )

        self.assertEqual(len(overlay.events), 1)

    def test_gateway_down_without_local_file_is_missing_not_replay(self) -> None:
        with tempfile.TemporaryDirectory() as temp_dir:
            adapter = V4ReplayAdapter(
                project_root=Path(temp_dir),
                client=FakeReplayClient(error=RuntimeError("gateway down")),
                ttl_seconds=0,
            )

            overlay = adapter.overlay()

            self.assertEqual(overlay.source_status.label, SOURCE_MISSING)
            self.assertNotEqual(overlay.source_status.label, SOURCE_V4_REPLAY_EVENT)

    def test_gateway_down_uses_cached_overlay_as_fallback_not_replay(self) -> None:
        client = FakeReplayClient([_event("evt_decision", "DECISION_EVENT", "decision_engine", {"action": "WAIT", "confidence": 0.5})])
        adapter = V4ReplayAdapter(client=client, ttl_seconds=0)
        first = adapter.overlay()
        client.error = RuntimeError("gateway down")

        second = adapter.overlay()

        self.assertEqual(first.source_status.label, SOURCE_V4_REPLAY_EVENT)
        self.assertEqual(second.source_status.label, SOURCE_FALLBACK)
        self.assertIn("cached read-only", second.source_status.message)

    def test_view_model_overlay_keeps_pyside_read_only_status_visible(self) -> None:
        adapter = V4ReplayAdapter(
            client=FakeReplayClient(
                [
                    _event(
                        "evt_intent",
                        "EXECUTION_INTENT",
                        "council_execution_bridge",
                        {
                            "intent_id": "dry_intent_1",
                            "candidate_id": "candidate_1",
                            "decision_id": "decision_1",
                            "created_at": "2026-06-28T13:40:36.536Z",
                            "candidate_timestamp": 1782654036536,
                            "stage": "stage_1_dry_run",
                            "mode": "dry_run",
                            "symbol": "BTC-USDT-SWAP",
                            "action": "SELL",
                            "dry_run": True,
                            "execution_allowed": False,
                            "approved_for_live": False,
                            "status": "recorded_dry_run",
                            "gate_results": [],
                            "risk_controls": {
                                "okx_call_allowed": False,
                                "trade_engine_call_allowed": False,
                            },
                        },
                    )
                ]
            ),
            ttl_seconds=0,
        )
        model = MissionControlViewModel.from_snapshot(MissionControlSnapshot()).with_v4_overlay(adapter.overlay())

        self.assertIn("V4 replay", model.online_status)
        self.assertEqual(model.narrative.action, "AUDIT_ONLY")
        self.assertIn("Stage 1", model.council.status)


def overlay_status():
    from trading_system.mission_control.v4_events.source_status import replay_ok

    return replay_ok("http://127.0.0.1:8787/replay", 1)


def _event(event_id: str, event_type: str, source: str, payload: dict[str, Any]) -> dict[str, Any]:
    return {
        "id": event_id,
        "timestamp": "2026-06-28T13:40:36.536Z",
        "type": event_type,
        "source": source,
        "payload": payload,
    }


class FakeHttpResponse:
    def __init__(self, body: bytes) -> None:
        self.body = body

    def __enter__(self) -> "FakeHttpResponse":
        return self

    def __exit__(self, exc_type: object, exc: object, tb: object) -> None:
        return None

    def read(self, size: int) -> bytes:
        return self.body


if __name__ == "__main__":
    unittest.main()
