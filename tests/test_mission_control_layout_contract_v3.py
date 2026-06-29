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

from PySide6.QtWidgets import QApplication, QLabel, QPushButton, QTabWidget

from trading_system.mission_control.control_room import MissionControlPage
from trading_system.mission_control.control_room_v3 import MissionControlPageV3
from trading_system.mission_control.models import MissionControlSnapshot
from trading_system.mission_control.window import MissionControlWindow


class MissionControlLayoutContractV3Test(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.app = QApplication.instance() or QApplication([])

    def test_mission_control_page_v3_exists(self) -> None:
        page = MissionControlPageV3()
        self.assertEqual(page.objectName(), "MissionControlRoot")
        self.assertTrue(hasattr(page, "top_bar"))
        self.assertTrue(hasattr(page, "left_scroll"))
        self.assertTrue(hasattr(page, "center_stage"))
        self.assertTrue(hasattr(page, "right_stack"))
        self.assertTrue(hasattr(page, "bottom_timeline"))

    def test_window_defaults_to_v3_and_legacy_env_falls_back(self) -> None:
        with patch.dict(os.environ, {"MISSION_CONTROL_USE_LEGACY_UI": ""}, clear=False):
            with _patched_window():
                window = MissionControlWindow(refresh_ms=60000)
                try:
                    self.assertIsInstance(window.page, MissionControlPageV3)
                finally:
                    window.close()

        with patch.dict(os.environ, {"MISSION_CONTROL_USE_LEGACY_UI": "1"}, clear=False):
            with _patched_window():
                window = MissionControlWindow(refresh_ms=60000)
                try:
                    self.assertIsInstance(window.page, MissionControlPage)
                finally:
                    window.close()

    def test_layout_contract_regions_and_no_right_tabs(self) -> None:
        with _patched_window():
            window = MissionControlWindow(refresh_ms=60000)
            try:
                window.resize(1672, 941)
                window.show()
                self.app.processEvents()
                page = window.page
                self.assertIsInstance(page, MissionControlPageV3)
                self.assertEqual(page.left_host.objectName(), "LeftColumn")
                self.assertEqual(page.center_stage.objectName(), "CenterStage")
                self.assertEqual(page.right_stack.objectName(), "RightColumn")
                self.assertEqual(page.bottom_timeline.objectName(), "BottomEpisodeTimeline")
                self.assertIsNone(window.findChild(QTabWidget, "RightMonitorTabs"))
                self.assertGreaterEqual(page.episodes.row.itemAt(0).widget().minimumWidth(), 240)
            finally:
                window.close()

    def test_major_labels_wrap_and_source_badges_exist(self) -> None:
        with _patched_window():
            window = MissionControlWindow(refresh_ms=60000)
            try:
                window.refresh()
                texts = "\n".join(_label_texts(window))
                for required in ["AI 自述", "当前理解", "当前犹豫", "当前行动", "下一步确认条件", "风险监控", "AI内部委员会", "剧集回放 / 决策日志"]:
                    self.assertIn(required, texts)
                self.assertTrue(window.page.narrative.quote.wordWrap())
                self.assertTrue(window.page.market.summary.wordWrap())
                self.assertTrue(_panel_has_text(window.page.profile, "Python快照"))
                self.assertTrue(_panel_has_text(window.page.vitals, "Python快照"))
                self.assertTrue(any(item in texts for item in ["缺失", "回放", "Python快照", "回退数据"]))
            finally:
                window.close()

    def test_offscreen_mount_and_no_execution_controls(self) -> None:
        with _patched_window():
            window = MissionControlWindow(refresh_ms=60000)
            try:
                window.resize(1440, 850)
                window.show()
                self.app.processEvents()
                self.assertGreater(window.page.width(), 0)
                self.assertEqual(window.findChildren(QPushButton), [])
                text = "\n".join(_label_texts(window))
                for forbidden in ["已下单", "执行交易", "点击执行", "批准交易", "一键执行", "开启实盘", "立即交易"]:
                    self.assertNotIn(forbidden, text)
            finally:
                window.close()


class FakeReader:
    def snapshot(self) -> MissionControlSnapshot:
        return MissionControlSnapshot()


class FakeReplayAdapter:
    def overlay(self) -> Any:
        from trading_system.mission_control.v4_events.types import V4MissionOverlay

        return V4MissionOverlay.missing("layout contract v3 test")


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
    return [label.text() for label in widget.findChildren(QLabel)]


def _panel_has_text(widget: Any, text: str) -> bool:
    return any(text in item for item in _label_texts(widget))


if __name__ == "__main__":
    unittest.main()
