from __future__ import annotations

import os
import sys
import unittest
from pathlib import Path
from types import SimpleNamespace
from typing import Any
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from PySide6.QtWidgets import QApplication, QLabel, QPushButton

from trading_system.mission_control.models import MissionControlSnapshot
from trading_system.mission_control.v4_events.event_cache import V4LiveEventCache
from trading_system.mission_control.v4_events.live_observation_session import ReadOnlyV4LiveObservationSession
from trading_system.mission_control.v4_events.live_ws_types import LiveWsConfig, LiveWsConnectionState
from trading_system.mission_control.v4_events.normalizer import normalize_event
from trading_system.mission_control.v4_events.types import (
    SOURCE_DEGRADED_CACHED,
    SOURCE_LOCAL_EVENT_FILE,
    SOURCE_MISSING,
    SOURCE_V4_LIVE_WS_EVENT,
    SOURCE_V4_REPLAY_EVENT,
    V4EventRecord,
    V4SourceStatus,
)
from trading_system.mission_control.v4_events.view_mapper import map_events_to_overlay
from trading_system.mission_control.window import MissionControlWindow


class LiveUiIntegrationTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.app = QApplication.instance() or QApplication([])

    def test_live_disabled_uses_stage_1_5_replay_adapter(self) -> None:
        with patch.dict(os.environ, {"MISSION_CONTROL_ENABLE_V4_LIVE_WS": "0"}, clear=False):
            with _patched_window_dependencies(live_overlay=_overlay(SOURCE_V4_LIVE_WS_EVENT), replay_overlay=_overlay(SOURCE_V4_REPLAY_EVENT)):
                window = MissionControlWindow(refresh_ms=60000)
                try:
                    window.refresh()
                    texts = _label_texts(window)
                    self.assertTrue(any(SOURCE_V4_REPLAY_EVENT in text for text in texts))
                    self.assertFalse(any(SOURCE_V4_LIVE_WS_EVENT in text for text in texts))
                    self.assertFalse(window.live_observation.enabled)
                finally:
                    window.close()

    def test_live_enabled_uses_live_observation_overlay(self) -> None:
        live_session = FakeLiveObservationSession(enabled=True, overlay=_overlay(SOURCE_V4_LIVE_WS_EVENT))
        with patch.dict(os.environ, {"MISSION_CONTROL_ENABLE_V4_LIVE_WS": "1"}, clear=False):
            with _patched_window_dependencies(live_session=live_session, replay_overlay=_overlay(SOURCE_V4_REPLAY_EVENT)):
                window = MissionControlWindow(refresh_ms=60000)
                try:
                    window.refresh()
                    texts = _label_texts(window)
                    self.assertTrue(live_session.started)
                    self.assertTrue(any(SOURCE_V4_LIVE_WS_EVENT in text for text in texts))
                    self.assertTrue(any(SOURCE_V4_LIVE_WS_EVENT in text for text in _labels(window.page.council)))
                    self.assertTrue(any(SOURCE_V4_LIVE_WS_EVENT in text for text in _labels(window.page.counterfactual)))
                    self.assertTrue(any(SOURCE_V4_LIVE_WS_EVENT in text for text in _labels(window.page.episodes)))
                finally:
                    window.close()
                self.assertTrue(live_session.stopped)

    def test_gateway_disconnected_displays_degraded_or_fallback_source(self) -> None:
        live_session = FakeLiveObservationSession(enabled=True, overlay=_overlay(SOURCE_DEGRADED_CACHED))
        with patch.dict(os.environ, {"MISSION_CONTROL_ENABLE_V4_LIVE_WS": "1"}, clear=False):
            with _patched_window_dependencies(live_session=live_session):
                window = MissionControlWindow(refresh_ms=60000)
                try:
                    window.refresh()
                    self.assertTrue(any(SOURCE_DEGRADED_CACHED in text for text in _label_texts(window)))
                finally:
                    window.close()

    def test_page_exposes_no_execution_or_approval_controls(self) -> None:
        live_session = FakeLiveObservationSession(enabled=True, overlay=_overlay(SOURCE_V4_LIVE_WS_EVENT))
        with patch.dict(os.environ, {"MISSION_CONTROL_ENABLE_V4_LIVE_WS": "1"}, clear=False):
            with _patched_window_dependencies(live_session=live_session):
                window = MissionControlWindow(refresh_ms=60000)
                try:
                    buttons = window.findChildren(QPushButton)
                    self.assertEqual(buttons, [])
                    text = "\n".join(_label_texts(window)).lower()
                    forbidden = ["approve execution", "execute trade", "place order", "strategy mutation", "promote learning"]
                    for phrase in forbidden:
                        self.assertNotIn(phrase, text)
                finally:
                    window.close()

    def test_all_required_source_labels_can_render_in_panels(self) -> None:
        for label in [
            SOURCE_V4_LIVE_WS_EVENT,
            SOURCE_V4_REPLAY_EVENT,
            SOURCE_DEGRADED_CACHED,
            SOURCE_LOCAL_EVENT_FILE,
            "FALLBACK",
            SOURCE_MISSING,
        ]:
            with self.subTest(label=label):
                overlay = _overlay(label)
                live_session = FakeLiveObservationSession(enabled=True, overlay=overlay)
                with patch.dict(os.environ, {"MISSION_CONTROL_ENABLE_V4_LIVE_WS": "1"}, clear=False):
                    with _patched_window_dependencies(live_session=live_session):
                        window = MissionControlWindow(refresh_ms=60000)
                        try:
                            window.refresh()
                            self.assertTrue(any(label in text for text in _label_texts(window)))
                        finally:
                            window.close()

    def test_window_source_does_not_call_mutation_or_execution_endpoints(self) -> None:
        combined = "\n".join(
            [
                (ROOT / "src" / "trading_system" / "mission_control" / "window.py").read_text(encoding="utf-8"),
                (ROOT / "src" / "trading_system" / "mission_control" / "control_room.py").read_text(encoding="utf-8"),
                (ROOT / "src" / "trading_system" / "mission_control" / "v4_events" / "live_observation_session.py").read_text(encoding="utf-8"),
            ]
        ).lower()

        self.assertNotIn("post /events", combined)
        self.assertNotIn("urlopen", combined)
        self.assertNotIn("/execute", combined)
        self.assertNotIn("/orders", combined)
        self.assertNotIn("/trade", combined)
        self.assertNotIn("okxclient", combined)
        self.assertNotIn("from trading_system.execution", combined)
        self.assertNotIn("tradeengine", combined.replace("trade engine", ""))
        self.assertNotIn("approve_execution", combined)

    def test_window_does_not_expose_strategy_or_learning_promotion_controls(self) -> None:
        public_page_names = {name for name in dir(MissionControlWindow) if not name.startswith("_")}
        forbidden = {"approve_execution", "promote_learning", "mutate_strategy", "execute", "trade", "order"}
        self.assertTrue(forbidden.isdisjoint(public_page_names))


class LiveObservationSessionTest(unittest.TestCase):
    def test_disabled_session_does_not_start_bridge(self) -> None:
        bridge = FakeBridge(cache=V4LiveEventCache(max_events=10), state=LiveWsConnectionState.DISABLED)
        session = ReadOnlyV4LiveObservationSession(config=LiveWsConfig(enabled=False), bridge=bridge)

        session.start()
        snapshot = session.snapshot()

        self.assertFalse(bridge.started)
        self.assertEqual(snapshot.connection_state, LiveWsConnectionState.DISABLED.value)
        self.assertEqual(snapshot.source_status.label, "DISCONNECTED")

    def test_enabled_session_maps_live_cache_to_overlay_snapshot(self) -> None:
        cache = V4LiveEventCache(max_events=10)
        cache.merge_live([_record("evt_session_live", "ARBITER_DECISION", SOURCE_V4_LIVE_WS_EVENT, {"final_action": "WAIT"})])
        bridge = FakeBridge(cache=cache, state=LiveWsConnectionState.SUBSCRIBED)
        session = ReadOnlyV4LiveObservationSession(config=LiveWsConfig(enabled=True), bridge=bridge)

        session.start()
        snapshot = session.snapshot()

        self.assertTrue(bridge.started)
        self.assertEqual(snapshot.source_status.label, SOURCE_V4_LIVE_WS_EVENT)
        self.assertIn(SOURCE_V4_LIVE_WS_EVENT, snapshot.overlay.council.status)

    def test_disconnected_live_session_marks_cached_data_degraded(self) -> None:
        cache = V4LiveEventCache(max_events=10)
        cache.merge_live([_record("evt_session_live", "ARBITER_DECISION", SOURCE_V4_LIVE_WS_EVENT, {"final_action": "WAIT"})])
        bridge = FakeBridge(cache=cache, state=LiveWsConnectionState.DISCONNECTED)
        session = ReadOnlyV4LiveObservationSession(config=LiveWsConfig(enabled=True), bridge=bridge)

        snapshot = session.snapshot()

        self.assertEqual(snapshot.source_status.label, SOURCE_DEGRADED_CACHED)
        self.assertTrue(snapshot.degraded)


class FakeReader:
    def snapshot(self) -> MissionControlSnapshot:
        return MissionControlSnapshot()


class FakeReplayAdapter:
    def __init__(self, overlay: Any) -> None:
        self._overlay = overlay

    def overlay(self) -> Any:
        return self._overlay


class FakeConfig:
    flush_ms = 500


class FakeLiveObservationSession:
    def __init__(self, enabled: bool, overlay: Any) -> None:
        self.enabled = enabled
        self.config = FakeConfig()
        self._overlay = overlay
        self.started = False
        self.stopped = False

    def start(self) -> None:
        self.started = True

    def stop(self) -> None:
        self.stopped = True

    def overlay(self) -> Any:
        return self._overlay


class FakeBridge:
    def __init__(self, cache: V4LiveEventCache, state: LiveWsConnectionState) -> None:
        self.cache = cache
        self.client = FakeLiveClient(state)
        self.started = False
        self.stopped = False

    def start(self) -> None:
        self.started = True

    def stop(self) -> None:
        self.stopped = True

    def diagnostics_snapshot(self) -> Any:
        return SimpleNamespace(
            enabled=True,
            started=self.started,
            replay_initial_sync_attempted=False,
            replay_initial_sync_failed=False,
            replay_error="",
            cache=self.cache.diagnostics_snapshot(),
        )


class FakeLiveClient:
    def __init__(self, state: LiveWsConnectionState) -> None:
        self._state = state

    def diagnostics_snapshot(self) -> Any:
        return SimpleNamespace(state=self._state)


def _patched_window_dependencies(
    live_session: FakeLiveObservationSession | None = None,
    live_overlay: Any | None = None,
    replay_overlay: Any | None = None,
):
    replay = replay_overlay or _overlay(SOURCE_V4_REPLAY_EVENT)
    session = live_session or FakeLiveObservationSession(enabled=False, overlay=live_overlay or _overlay(SOURCE_V4_LIVE_WS_EVENT))
    return patch.multiple(
        "trading_system.mission_control.window",
        MissionControlReader=lambda: FakeReader(),
        V4ReplayAdapter=lambda: FakeReplayAdapter(replay),
        ReadOnlyV4LiveObservationSession=lambda: session,
    )


def _overlay(label: str):
    status = V4SourceStatus(label=label, ok=label not in {SOURCE_DEGRADED_CACHED, SOURCE_MISSING, "FALLBACK"}, message=f"{label} test source", event_count=3)
    return map_events_to_overlay(
        [
            _record("evt_proposal", "AGENT_PROPOSAL", label, {"agent_id": "guardian", "proposal": {"action": "WAIT", "confidence": 0.6}}),
            _record("evt_counter", "COUNTERFACTUAL_EVENT", label, {"baseDecisionAction": "WAIT", "ifTrade": {"expectedOutcome": "noisy"}, "ifWait": {"expectedOutcome": "safer"}, "regretScore": 0.13}),
            _record("evt_arbiter", "ARBITER_DECISION", label, {"final_action": "WAIT", "symbol": "BTC-USDT-SWAP", "confidence": 0.66, "council_consensus": 0.57, "internal_conflict": 0.22, "arbiter_reasoning": "display only", "winning_agents": ["guardian"], "dissenting_agents": ["scout"], "risk_vetoed": False}),
        ],
        status,
    )


def _record(event_id: str, event_type: str, source_label: str, payload: dict[str, object]) -> V4EventRecord:
    record = normalize_event(
        {
            "id": f"{event_id}_{source_label}",
            "timestamp": "2026-06-29T04:00:00.000Z",
            "type": event_type,
            "source": "stage2c_ui_test",
            "payload": payload,
        },
        source_label,
    )
    assert record is not None
    return record


def _label_texts(window: MissionControlWindow) -> list[str]:
    return _labels(window)


def _labels(widget: Any) -> list[str]:
    return [label.text() for label in widget.findChildren(QLabel)]


if __name__ == "__main__":
    unittest.main()
