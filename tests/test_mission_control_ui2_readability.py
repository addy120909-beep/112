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

from PySide6.QtWidgets import QApplication, QPushButton, QTabWidget

from trading_system.mission_control.models import MissionControlSnapshot
from trading_system.mission_control.view_model import event_display_name, source_display_name
from trading_system.mission_control.v4_events.types import (
    SOURCE_DEGRADED_CACHED,
    SOURCE_FALLBACK,
    SOURCE_MISSING,
    SOURCE_STALE,
    SOURCE_V4_LIVE_WS_EVENT,
    SOURCE_V4_REPLAY_EVENT,
)
from trading_system.mission_control.window import MissionControlWindow


class MissionControlUi2ReadabilityTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.app = QApplication.instance() or QApplication([])

    def test_source_labels_and_audit_wording_remain_safe(self) -> None:
        self.assertEqual(source_display_name(SOURCE_V4_LIVE_WS_EVENT), "实时流")
        self.assertEqual(source_display_name(SOURCE_V4_REPLAY_EVENT), "回放")
        self.assertEqual(source_display_name(SOURCE_DEGRADED_CACHED), "缓存降级")
        self.assertEqual(source_display_name(SOURCE_FALLBACK), "回退数据")
        self.assertEqual(source_display_name(SOURCE_MISSING), "缺失")
        self.assertEqual(source_display_name(SOURCE_STALE), "过期")
        self.assertNotEqual(source_display_name(SOURCE_V4_REPLAY_EVENT), "实时流")
        self.assertNotEqual(source_display_name(SOURCE_DEGRADED_CACHED), "实时流")
        self.assertNotEqual(source_display_name(SOURCE_STALE), "实时流")
        self.assertEqual(event_display_name("EXECUTION_CANDIDATE"), "执行候选审计")
        self.assertEqual(event_display_name("EXECUTION_INTENT"), "执行意图审计")

    def test_offscreen_layout_has_tabs_readable_sections_and_no_controls(self) -> None:
        with _patched_window():
            window = MissionControlWindow(refresh_ms=60000)
            try:
                window.resize(1680, 960)
                window.show()
                self.app.processEvents()
                texts = "\n".join(_label_texts(window))
                for required in ["观察对象", "当前理解", "当前犹豫", "当前行动", "下一步确认条件", "回退图形 / 非实时行情"]:
                    self.assertIn(required, texts)
                self.assertTrue(hasattr(window.page, "right_stack"))
                self.assertIsNone(window.findChild(QTabWidget, "RightMonitorTabs"))
                self.assertGreaterEqual(window.page.episodes.row.itemAt(0).widget().minimumWidth(), 240)
                self.assertEqual(window.findChildren(QPushButton), [])
                for forbidden in ["已下单", "执行交易", "点击执行", "批准交易", "一键执行", "开启实盘"]:
                    self.assertNotIn(forbidden, texts)
            finally:
                window.close()

    def test_main_panels_exist(self) -> None:
        with _patched_window():
            window = MissionControlWindow(refresh_ms=60000)
            try:
                for name in [
                    "top_bar",
                    "profile",
                    "vitals",
                    "positions",
                    "watchlist",
                    "narrative",
                    "timeline",
                    "market",
                    "risk",
                    "learning",
                    "behavior",
                    "exceptions",
                    "counterfactual",
                    "council",
                    "episodes",
                ]:
                    self.assertTrue(hasattr(window.page, name), name)
            finally:
                window.close()

    def test_visible_source_labels_are_shortened_for_readability(self) -> None:
        from trading_system.mission_control.control_room import MetricCard, source_display_short
        from trading_system.mission_control.view_model import StatusItem

        self.assertEqual(source_display_short("回放 · V4_REPLAY_EVENT"), "回放")
        card = MetricCard("数据来源")
        card.update_item(StatusItem("数据来源", "回放 · V4_REPLAY_EVENT", "回放 · V4_REPLAY_EVENT | replay ok"))
        self.assertEqual(card.value.text(), "回放")
        self.assertNotIn("V4_REPLAY_EVENT", card.caption.text())
        self.assertIn("V4_REPLAY_EVENT", card.value.toolTip())


class FakeReader:
    def snapshot(self) -> MissionControlSnapshot:
        return MissionControlSnapshot()


class FakeReplayAdapter:
    def overlay(self) -> Any:
        from trading_system.mission_control.v4_events.types import V4MissionOverlay

        return V4MissionOverlay.missing("ui2 readability test")


class FakeLiveObservationSession:
    enabled = False

    def stop(self) -> None:
        return None


def _patched_window():
    return patch.multiple(
        "trading_system.mission_control.window",
        MissionControlReader=lambda: FakeReader(),
        V4ReplayAdapter=lambda: FakeReplayAdapter(),
        ReadOnlyV4LiveObservationSession=lambda: FakeLiveObservationSession(),
    )


def _label_texts(widget: Any) -> list[str]:
    from PySide6.QtWidgets import QLabel

    return [label.text() for label in widget.findChildren(QLabel)]


if __name__ == "__main__":
    unittest.main()
