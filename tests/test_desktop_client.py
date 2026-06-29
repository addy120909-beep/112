from __future__ import annotations

import os
import sys
import unittest
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from PySide6.QtWidgets import QApplication

from trading_system.desktop.windows.main_window import MainWindow
from trading_system.mission_control.control_room import MissionControlPage
from trading_system.mission_control.control_room_v3 import MissionControlPageV3


class DesktopClientCompatibilityTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.app = QApplication.instance() or QApplication([])

    def test_legacy_main_window_aliases_new_mission_control(self) -> None:
        window = MainWindow(refresh_ms=60000)
        try:
            self.assertIsInstance(window.centralWidget(), MissionControlPageV3)
            self.assertEqual(window.centralWidget().objectName(), "MissionControlRoot")
        finally:
            window.close()

    def test_legacy_ui_env_var_falls_back_to_old_page(self) -> None:
        previous = os.environ.get("MISSION_CONTROL_USE_LEGACY_UI")
        os.environ["MISSION_CONTROL_USE_LEGACY_UI"] = "1"
        try:
            window = MainWindow(refresh_ms=60000)
            try:
                self.assertIsInstance(window.centralWidget(), MissionControlPage)
            finally:
                window.close()
        finally:
            if previous is None:
                os.environ.pop("MISSION_CONTROL_USE_LEGACY_UI", None)
            else:
                os.environ["MISSION_CONTROL_USE_LEGACY_UI"] = previous

    def test_legacy_desktop_services_are_removed(self) -> None:
        self.assertFalse((ROOT / "src" / "trading_system" / "desktop" / "services").exists())
        self.assertFalse((ROOT / "src" / "trading_system" / "desktop" / "models.py").exists())

    def test_mission_control_shows_only_one_visible_top_level_window(self) -> None:
        window = MainWindow(refresh_ms=60000)
        try:
            window.show()
            self.app.processEvents()
            visible_non_main = [
                widget
                for widget in self.app.topLevelWidgets()
                if widget.isVisible() and widget is not window
            ]
            self.assertEqual([], visible_non_main)
        finally:
            window.close()


if __name__ == "__main__":
    unittest.main()
