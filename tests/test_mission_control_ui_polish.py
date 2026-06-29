from __future__ import annotations

import os
import sys
import unittest
from pathlib import Path
from typing import Any
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from PySide6.QtWidgets import QApplication, QLabel, QPushButton

from trading_system.mission_control.models import MissionControlSnapshot
from trading_system.mission_control.v4_events.normalizer import normalize_event
from trading_system.mission_control.v4_events.types import (
    SOURCE_CONNECTING,
    SOURCE_DEGRADED_CACHED,
    SOURCE_DISCONNECTED,
    SOURCE_ERROR,
    SOURCE_FALLBACK,
    SOURCE_LOCAL_EVENT_FILE,
    SOURCE_MISSING,
    SOURCE_REAL_PYTHON_SNAPSHOT,
    SOURCE_RECONNECTING,
    SOURCE_STALE,
    SOURCE_V4_LIVE_WS_EVENT,
    SOURCE_V4_REPLAY_EVENT,
    V4EventRecord,
    V4SourceStatus,
)
from trading_system.mission_control.v4_events.view_mapper import map_events_to_overlay
from trading_system.mission_control.view_model import (
    MissionControlViewModel,
    event_display_name,
    source_badge_text,
    source_display_name,
)
from trading_system.mission_control.window import MissionControlWindow


class MissionControlUiPolishTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.app = QApplication.instance() or QApplication([])

    def test_source_labels_have_chinese_display_names(self) -> None:
        expected = {
            SOURCE_V4_LIVE_WS_EVENT: "实时流",
            SOURCE_V4_REPLAY_EVENT: "回放",
            SOURCE_DEGRADED_CACHED: "缓存降级",
            SOURCE_LOCAL_EVENT_FILE: "本地事件文件",
            SOURCE_REAL_PYTHON_SNAPSHOT: "Python快照",
            SOURCE_FALLBACK: "回退数据",
            SOURCE_MISSING: "缺失",
            SOURCE_STALE: "过期",
            SOURCE_ERROR: "错误",
            SOURCE_DISCONNECTED: "未连接",
            SOURCE_CONNECTING: "连接中",
            SOURCE_RECONNECTING: "重连中",
        }
        for label, display in expected.items():
            with self.subTest(label=label):
                self.assertEqual(source_display_name(label), display)
                self.assertIn(label, source_badge_text(label))
                self.assertIn(display, source_badge_text(label))

    def test_fallback_replay_and_degraded_do_not_display_as_live(self) -> None:
        for label in [SOURCE_V4_REPLAY_EVENT, SOURCE_DEGRADED_CACHED, SOURCE_FALLBACK, SOURCE_LOCAL_EVENT_FILE, SOURCE_MISSING, SOURCE_STALE]:
            with self.subTest(label=label):
                self.assertNotEqual(source_display_name(label), "实时流")

    def test_audit_wording_for_execution_events(self) -> None:
        self.assertEqual(event_display_name("EXECUTION_CANDIDATE"), "执行候选审计")
        self.assertEqual(event_display_name("EXECUTION_INTENT"), "执行意图审计")
        self.assertEqual(event_display_name("RISK_VETO"), "风险哨兵否决")
        self.assertEqual(event_display_name("ARBITER_DECISION"), "首席仲裁决策")
        self.assertEqual(event_display_name("PROMOTION_GATE_EVENT"), "晋级门审计")

    def test_view_model_uses_audit_only_wording(self) -> None:
        model = _model(
            SOURCE_V4_LIVE_WS_EVENT,
            [
                _record("candidate", "EXECUTION_CANDIDATE", {"action": "BUY", "symbol": "BTC-USDT-SWAP", "shadow_mode": True}),
                _record("intent", "EXECUTION_INTENT", {"action": "BUY", "symbol": "BTC-USDT-SWAP", "dry_run": True}),
                _record("veto", "RISK_VETO", {"vetoed": True, "reason": "drawdown"}),
                _record("arbiter", "ARBITER_DECISION", {"final_action": "WAIT", "internal_conflict": 0.21, "council_consensus": 0.68}),
                _record("learning", "LEARNING_UPDATE", {"trajectoryId": "ui1", "reward": {"finalScore": 0.42}, "shadowMode": True}),
                _record("promotion", "PROMOTION_GATE_EVENT", {"version": "v4.1", "approved": False, "reason": "shadow only"}),
            ],
        )
        text = "\n".join(_model_text(model))

        self.assertIn("执行候选审计", text)
        self.assertIn("执行意图审计", text)
        self.assertIn("仅审计", text)
        self.assertIn("风险哨兵否决", text)
        self.assertIn("首席仲裁", text)
        self.assertIn("晋级门审计", text)
        self.assertIn("仅观察", text)
        self.assertNotIn("执行交易", text)
        self.assertNotIn("已下单", text)

    def test_window_exposes_source_badges_on_required_panels(self) -> None:
        with _patched_window(_overlay(SOURCE_V4_LIVE_WS_EVENT)):
            window = MissionControlWindow(refresh_ms=60000)
            try:
                window.refresh()
                self.assertTrue(_panel_has_text(window.page.top_bar, "实时流"))
                self.assertTrue(_panel_has_text(window.page.council, "实时流"))
                self.assertTrue(_panel_has_text(window.page.counterfactual, "实时流"))
                self.assertTrue(_panel_has_text(window.page.episodes, "实时流"))
                self.assertTrue(_panel_has_text(window.page.timeline, "实时流"))
                self.assertTrue(_panel_has_text(window.page.narrative, "实时流"))
                self.assertTrue(_panel_has_text(window.page.learning, "实时流"))
                self.assertTrue(_panel_has_text(window.page.risk, "实时流"))
                self.assertTrue(_panel_has_text(window.page.profile, "Python快照"))
                self.assertTrue(_panel_has_text(window.page.vitals, "Python快照"))
            finally:
                window.close()

    def test_top_status_can_display_replay_degraded_connection_and_fallback(self) -> None:
        for label, display in [
            (SOURCE_V4_REPLAY_EVENT, "回放"),
            (SOURCE_DEGRADED_CACHED, "缓存降级"),
            (SOURCE_FALLBACK, "回退数据"),
            (SOURCE_DISCONNECTED, "未连接"),
            (SOURCE_CONNECTING, "连接中"),
            (SOURCE_RECONNECTING, "重连中"),
            (SOURCE_STALE, "过期"),
            (SOURCE_ERROR, "错误"),
        ]:
            with self.subTest(label=label):
                with _patched_window(_overlay(label)):
                    window = MissionControlWindow(refresh_ms=60000)
                    try:
                        window.refresh()
                        texts = _labels(window.page.top_bar)
                        self.assertTrue(any(display in item for item in texts))
                        if label != SOURCE_V4_LIVE_WS_EVENT:
                            self.assertFalse(any(item.startswith("实时流") for item in texts if label in item))
                    finally:
                        window.close()

    def test_ui_has_no_execution_approval_or_strategy_controls(self) -> None:
        with _patched_window(_overlay(SOURCE_V4_LIVE_WS_EVENT)):
            window = MissionControlWindow(refresh_ms=60000)
            try:
                self.assertEqual(window.findChildren(QPushButton), [])
                text = "\n".join(_labels(window))
                forbidden = [
                    "点击执行",
                    "确认下单",
                    "批准交易",
                    "自动实盘",
                    "一键执行",
                    "上线策略",
                    "开启实盘",
                    "立即交易",
                    "学习已生效到实盘",
                ]
                for phrase in forbidden:
                    self.assertNotIn(phrase, text)
            finally:
                window.close()

    def test_market_fallback_chart_is_explicitly_marked(self) -> None:
        with _patched_window(_overlay(SOURCE_FALLBACK)):
            window = MissionControlWindow(refresh_ms=60000)
            try:
                window.refresh()
                self.assertTrue(_panel_has_text(window.page.market, "回退图形 / 非实时行情"))
                self.assertTrue(window.page.market.chart.chart_is_fallback)
            finally:
                window.close()

    def test_offscreen_mount_does_not_crash(self) -> None:
        with _patched_window(_overlay(SOURCE_DEGRADED_CACHED)):
            window = MissionControlWindow(refresh_ms=60000)
            try:
                window.resize(1440, 900)
                window.show()
                self.app.processEvents()
                self.assertTrue(window.page.width() > 0)
                self.assertTrue(_panel_has_text(window.page.risk, "缓存降级"))
            finally:
                window.close()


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
    enabled = True
    config = FakeConfig()

    def __init__(self, overlay: Any) -> None:
        self._overlay = overlay

    def start(self) -> None:
        return None

    def stop(self) -> None:
        return None

    def overlay(self) -> Any:
        return self._overlay


def _patched_window(overlay: Any):
    session = FakeLiveObservationSession(overlay)
    return patch.multiple(
        "trading_system.mission_control.window",
        MissionControlReader=lambda: FakeReader(),
        V4ReplayAdapter=lambda: FakeReplayAdapter(overlay),
        ReadOnlyV4LiveObservationSession=lambda: session,
    )


def _overlay(label: str):
    events = [
        _record("proposal", "AGENT_PROPOSAL", {"agent_id": "guardian", "proposal": {"action": "WAIT", "confidence": 0.62}}, label),
        _record("counter", "COUNTERFACTUAL_EVENT", {"baseDecisionAction": "WAIT", "ifTrade": {"expectedOutcome": "noisy"}, "ifWait": {"expectedOutcome": "safer"}, "regretScore": 0.12}, label),
        _record("arbiter", "ARBITER_DECISION", {"final_action": "WAIT", "internal_conflict": 0.2, "council_consensus": 0.71, "winning_agents": ["guardian"], "dissenting_agents": ["scout"]}, label),
        _record("veto", "RISK_VETO", {"vetoed": True, "reason": "drawdown"}, label),
        _record("candidate", "EXECUTION_CANDIDATE", {"action": "BUY", "symbol": "BTC-USDT-SWAP", "shadow_mode": True}, label),
        _record("learning", "LEARNING_UPDATE", {"trajectoryId": "ui1", "reward": {"finalScore": 0.42}, "shadowMode": True}, label),
        _record("promotion", "PROMOTION_GATE_EVENT", {"version": "v4.1", "approved": False, "reason": "shadow only"}, label),
    ]
    status = V4SourceStatus(label=label, ok=label == SOURCE_V4_LIVE_WS_EVENT or label == SOURCE_V4_REPLAY_EVENT, message=f"{label} polish test", event_count=len(events))
    return map_events_to_overlay(events, status)


def _record(event_id: str, event_type: str, payload: dict[str, object], source_label: str = SOURCE_V4_LIVE_WS_EVENT) -> V4EventRecord:
    record = normalize_event(
        {
            "id": f"{event_id}_{source_label}",
            "timestamp": "2026-06-29T08:00:00.000Z",
            "type": event_type,
            "source": "ui_polish_test",
            "payload": payload,
        },
        source_label,
    )
    assert record is not None
    return record


def _model(label: str, events: list[V4EventRecord]) -> MissionControlViewModel:
    status = V4SourceStatus(label=label, ok=label == SOURCE_V4_LIVE_WS_EVENT, message="ui polish", event_count=len(events))
    return MissionControlViewModel.from_snapshot(MissionControlSnapshot()).with_v4_overlay(map_events_to_overlay(events, status))


def _labels(widget: Any) -> list[str]:
    return [label.text() for label in widget.findChildren(QLabel)]


def _panel_has_text(widget: Any, text: str) -> bool:
    return any(text in item for item in _labels(widget))


def _model_text(model: MissionControlViewModel) -> list[str]:
    items = [
        model.online_status,
        model.source_text,
        model.narrative.quote,
        model.narrative.recap,
        model.council.status,
        model.council.summary,
        model.council.risk_note,
        model.council.dry_run_note,
        model.counterfactual.source,
        model.counterfactual.if_trade,
        model.counterfactual.if_wait,
        model.risk.health_text,
    ]
    items.extend(step.title + " " + step.detail + " " + step.audit_marker for step in model.timeline)
    items.extend(episode.title + " " + episode.body + " " + episode.audit_marker for episode in model.episodes)
    items.extend(metric.label + " " + metric.value + " " + metric.caption for metric in model.risk.metrics)
    items.extend(model.learning.patterns)
    items.extend(model.learning.behavior)
    items.extend(model.learning.suggestions)
    items.extend(model.learning.versions)
    return items


if __name__ == "__main__":
    unittest.main()
