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
    SOURCE_FALLBACK,
    SOURCE_LOCAL_EVENT_FILE,
    SOURCE_MISSING,
    SOURCE_REAL_PYTHON_SNAPSHOT,
    SOURCE_STALE,
    SOURCE_V4_LIVE_WS_EVENT,
    SOURCE_V4_REPLAY_EVENT,
    V4EventRecord,
    V4SourceStatus,
)
from trading_system.mission_control.v4_events.view_mapper import map_events_to_overlay
from trading_system.mission_control.view_model import MissionControlViewModel
from trading_system.mission_control.window import MissionControlWindow


class LiveDegradedSessionTest(unittest.TestCase):
    def test_gateway_down_keeps_cache_with_degraded_label(self) -> None:
        cache = V4LiveEventCache(max_events=10)
        cache.merge_live([_record("evt_live", "ARBITER_DECISION", SOURCE_V4_LIVE_WS_EVENT)])
        bridge = FakeBridge(cache=cache, state=LiveWsConnectionState.RECONNECTING, degraded_reason="socket disconnected")
        session = ReadOnlyV4LiveObservationSession(config=LiveWsConfig(enabled=True), bridge=bridge)

        snapshot = session.snapshot()

        self.assertEqual(snapshot.source_status.label, SOURCE_DEGRADED_CACHED)
        self.assertTrue(snapshot.degraded)
        self.assertEqual(snapshot.cache_snapshot.diagnostics.cache_size, 1)  # type: ignore[union-attr]
        self.assertIn("socket disconnected", snapshot.source_status.message)

    def test_fallback_labels_do_not_masquerade_as_live(self) -> None:
        for label in [SOURCE_V4_REPLAY_EVENT, SOURCE_LOCAL_EVENT_FILE, SOURCE_REAL_PYTHON_SNAPSHOT, SOURCE_FALLBACK, SOURCE_MISSING]:
            with self.subTest(label=label):
                model = MissionControlViewModel.from_snapshot(MissionControlSnapshot())
                overlay = map_events_to_overlay(
                    [_record(f"evt_{label}", "COUNTERFACTUAL_EVENT", label)] if label != SOURCE_MISSING else [],
                    V4SourceStatus(label=label, ok=label not in {SOURCE_FALLBACK, SOURCE_MISSING}, message=f"{label} source"),
                )

                rendered = model.with_v4_overlay(overlay)

                self.assertIn(label, rendered.online_status)
                if label != SOURCE_V4_LIVE_WS_EVENT:
                    self.assertNotIn("V4 live V4_LIVE_WS_EVENT", rendered.online_status)

    def test_replay_fallback_available_when_live_disabled(self) -> None:
        session = ReadOnlyV4LiveObservationSession(config=LiveWsConfig(enabled=False), bridge=FakeBridge())

        session.start()
        snapshot = session.snapshot()

        self.assertFalse(snapshot.enabled)
        self.assertEqual(snapshot.connection_state, LiveWsConnectionState.DISABLED.value)
        self.assertEqual(snapshot.source_status.label, "DISCONNECTED")

    def test_local_file_fallback_can_enter_cache(self) -> None:
        cache = V4LiveEventCache(max_events=10)
        cache.merge_local_file([_record("evt_local", "EXECUTION_INTENT", SOURCE_LOCAL_EVENT_FILE)])
        bridge = FakeBridge(cache=cache, state=LiveWsConnectionState.ERROR)
        session = ReadOnlyV4LiveObservationSession(config=LiveWsConfig(enabled=True), bridge=bridge)

        snapshot = session.snapshot()

        self.assertEqual(snapshot.source_status.label, SOURCE_LOCAL_EVENT_FILE)
        self.assertIn(SOURCE_LOCAL_EVENT_FILE, snapshot.overlay.council.status)

    def test_python_snapshot_fallback_label_renders(self) -> None:
        model = MissionControlViewModel.from_snapshot(MissionControlSnapshot())
        overlay = map_events_to_overlay(
            [],
            V4SourceStatus(label=SOURCE_REAL_PYTHON_SNAPSHOT, ok=True, message="Python snapshot fallback"),
        )

        rendered = model.with_v4_overlay(overlay)

        self.assertIn(SOURCE_REAL_PYTHON_SNAPSHOT, rendered.online_status)

    def test_stale_live_data_displays_stale_or_degraded(self) -> None:
        empty_session = ReadOnlyV4LiveObservationSession(
            config=LiveWsConfig(enabled=True),
            bridge=FakeBridge(cache=V4LiveEventCache(max_events=10), state=LiveWsConnectionState.STALE, degraded_reason="stale"),
        )
        cached = V4LiveEventCache(max_events=10)
        cached.merge_live([_record("evt_stale", "RISK_VETO", SOURCE_V4_LIVE_WS_EVENT)])
        cached_session = ReadOnlyV4LiveObservationSession(
            config=LiveWsConfig(enabled=True),
            bridge=FakeBridge(cache=cached, state=LiveWsConnectionState.STALE, degraded_reason="stale"),
        )

        self.assertEqual(empty_session.snapshot().source_status.label, SOURCE_STALE)
        self.assertEqual(cached_session.snapshot().source_status.label, SOURCE_DEGRADED_CACHED)


class LiveDegradedUiStateTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.app = QApplication.instance() or QApplication([])

    def test_top_status_bar_renders_connection_source_states(self) -> None:
        for label in [
            SOURCE_V4_LIVE_WS_EVENT,
            SOURCE_V4_REPLAY_EVENT,
            SOURCE_DEGRADED_CACHED,
            SOURCE_LOCAL_EVENT_FILE,
            SOURCE_REAL_PYTHON_SNAPSHOT,
            SOURCE_FALLBACK,
            SOURCE_MISSING,
            "DISCONNECTED",
            "RECONNECTING",
            SOURCE_STALE,
            "ERROR",
        ]:
            with self.subTest(label=label):
                window = _window_with_overlay(_overlay(label))
                try:
                    window.refresh()
                    self.assertTrue(any(label in text for text in _label_texts(window)))
                finally:
                    window.close()

    def test_panels_render_degraded_cached_markers(self) -> None:
        window = _window_with_overlay(_overlay(SOURCE_DEGRADED_CACHED))
        try:
            window.refresh()
            self.assertTrue(any(SOURCE_DEGRADED_CACHED in text for text in _labels(window.page.council)))
            self.assertTrue(any(SOURCE_DEGRADED_CACHED in text for text in _labels(window.page.counterfactual)))
            self.assertTrue(any(SOURCE_DEGRADED_CACHED in text for text in _labels(window.page.episodes)))
            self.assertTrue(any(SOURCE_DEGRADED_CACHED in text for text in _labels(window.page.risk)))
        finally:
            window.close()

    def test_ui_exposes_no_execution_approval_strategy_or_promotion_controls(self) -> None:
        window = _window_with_overlay(_overlay(SOURCE_DEGRADED_CACHED))
        try:
            buttons = window.findChildren(QPushButton)
            self.assertEqual(buttons, [])
            text = "\n".join(_label_texts(window)).lower()
            for phrase in [
                "approve execution",
                "execute trade",
                "place order",
                "strategy mutation",
                "promote learning",
                "approval button",
            ]:
                self.assertNotIn(phrase, text)
        finally:
            window.close()

    def test_ui_does_not_crash_with_stale_overlay(self) -> None:
        window = _window_with_overlay(_overlay(SOURCE_STALE))
        try:
            window.refresh()
            self.assertTrue(any(SOURCE_STALE in text for text in _label_texts(window)))
        finally:
            window.close()


class LiveDegradedSafetyTest(unittest.TestCase):
    def test_stage2d_sources_do_not_call_mutation_endpoints_or_execution_paths(self) -> None:
        files = [
            ROOT / "src" / "trading_system" / "mission_control" / "v4_events" / "live_ws_client.py",
            ROOT / "src" / "trading_system" / "mission_control" / "v4_events" / "live_observation_session.py",
            ROOT / "src" / "trading_system" / "mission_control" / "window.py",
            ROOT / "src" / "trading_system" / "mission_control" / "control_room.py",
        ]
        combined = "\n".join(path.read_text(encoding="utf-8") for path in files).lower()

        self.assertNotIn("post /events", combined)
        self.assertNotIn("/execute", combined)
        self.assertNotIn("/orders", combined)
        self.assertNotIn("/trade", combined)
        self.assertNotIn("okxclient", combined)
        self.assertNotIn("from trading_system.execution", combined)
        self.assertNotIn("approve_execution", combined)
        self.assertNotIn("promote_learning", combined)


class FakeReader:
    def snapshot(self) -> MissionControlSnapshot:
        return MissionControlSnapshot()


class FakeReplayAdapter:
    def overlay(self) -> Any:
        return _overlay(SOURCE_V4_REPLAY_EVENT)


class FakeLiveObservationSession:
    def __init__(self, overlay: Any) -> None:
        self.enabled = True
        self.config = SimpleNamespace(flush_ms=500)
        self._overlay = overlay
        self.started = False

    def start(self) -> None:
        self.started = True

    def stop(self) -> None:
        pass

    def overlay(self) -> Any:
        return self._overlay


class FakeBridge:
    def __init__(
        self,
        cache: V4LiveEventCache | None = None,
        state: LiveWsConnectionState = LiveWsConnectionState.DISABLED,
        degraded_reason: str = "",
    ) -> None:
        self.cache = cache or V4LiveEventCache(max_events=10)
        self.client = FakeClient(state, degraded_reason)
        self.started = False

    def start(self) -> None:
        self.started = True

    def stop(self) -> None:
        pass

    def diagnostics_snapshot(self) -> Any:
        return SimpleNamespace(
            enabled=True,
            started=self.started,
            replay_initial_sync_attempted=False,
            replay_initial_sync_failed=False,
            replay_error="",
            cache=self.cache.diagnostics_snapshot(),
        )


class FakeClient:
    def __init__(self, state: LiveWsConnectionState, degraded_reason: str) -> None:
        self._state = state
        self._degraded_reason = degraded_reason

    def diagnostics_snapshot(self) -> Any:
        return SimpleNamespace(state=self._state, degraded_reason=self._degraded_reason)


def _window_with_overlay(overlay: Any) -> MissionControlWindow:
    patches = patch.multiple(
        "trading_system.mission_control.window",
        MissionControlReader=lambda: FakeReader(),
        V4ReplayAdapter=lambda: FakeReplayAdapter(),
        ReadOnlyV4LiveObservationSession=lambda: FakeLiveObservationSession(overlay),
    )
    patches.start()
    window = MissionControlWindow(refresh_ms=60000)
    original_close = window.close

    def close_with_patch() -> None:
        try:
            original_close()
        finally:
            patches.stop()

    window.close = close_with_patch  # type: ignore[method-assign]
    return window


def _overlay(label: str):
    status = V4SourceStatus(
        label=label,
        ok=label in {SOURCE_V4_LIVE_WS_EVENT, SOURCE_V4_REPLAY_EVENT, SOURCE_LOCAL_EVENT_FILE, SOURCE_REAL_PYTHON_SNAPSHOT},
        message=f"{label} stage2d source",
        event_count=3,
    )
    return map_events_to_overlay(
        [
            _record("evt_counter", "COUNTERFACTUAL_EVENT", label),
            _record("evt_arbiter", "ARBITER_DECISION", label),
            _record("evt_risk", "RISK_VETO", label),
            _record("evt_candidate", "EXECUTION_CANDIDATE", label),
        ],
        status,
    )


def _record(event_id: str, event_type: str, source_label: str) -> V4EventRecord:
    payload: dict[str, object] = {"value": event_id}
    if event_type == "ARBITER_DECISION":
        payload = {"final_action": "WAIT", "symbol": "BTC-USDT-SWAP", "confidence": 0.6}
    elif event_type == "COUNTERFACTUAL_EVENT":
        payload = {"baseDecisionAction": "WAIT", "ifTrade": {"expectedOutcome": "riskier"}, "ifWait": {"expectedOutcome": "safer"}, "regretScore": 0.1}
    elif event_type == "RISK_VETO":
        payload = {"vetoed": True, "reason": "display-only degraded test"}
    elif event_type == "EXECUTION_CANDIDATE":
        payload = {"shadow_mode": True, "approved_for_live": False, "action": "BUY", "symbol": "BTC-USDT-SWAP"}
    elif event_type == "EXECUTION_INTENT":
        payload = {"dry_run": True, "execution_allowed": False, "action": "BUY", "symbol": "BTC-USDT-SWAP"}
    record = normalize_event(
        {
            "id": f"{event_id}_{source_label}",
            "timestamp": "2026-06-29T05:30:00.000Z",
            "type": event_type,
            "source": "stage2d_degraded_test",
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
