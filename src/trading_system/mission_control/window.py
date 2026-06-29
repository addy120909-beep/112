from __future__ import annotations

import os

from PySide6.QtCore import QTimer, Qt
from PySide6.QtWidgets import QApplication, QMainWindow

from trading_system.mission_control.control_room import MissionControlPage
from trading_system.mission_control.control_room_v3 import MissionControlPageV3
from trading_system.mission_control.data_reader import MissionControlReader
from trading_system.mission_control.models import MissionControlSnapshot
from trading_system.mission_control.theme import MISSION_CONTROL_QSS, configure_mission_control_font
from trading_system.mission_control.ui_components import disposal_parent
from trading_system.mission_control.v4_events import V4ReplayAdapter
from trading_system.mission_control.v4_events.live_observation_session import ReadOnlyV4LiveObservationSession
from trading_system.mission_control.view_model import MissionControlViewModel


class MissionControlWindow(QMainWindow):
    def __init__(self, refresh_ms: int = 5000) -> None:
        super().__init__()
        self._ensure_app_style()
        self.setWindowTitle("Mission Control | AI交易员观察台")
        self.resize(1680, 960)
        self.reader = MissionControlReader()
        self.v4_adapter = V4ReplayAdapter()
        self.live_observation = ReadOnlyV4LiveObservationSession()
        if self.live_observation.enabled:
            self.live_observation.start()
        self._refreshing = False
        self._selected_agent_id = "TraderAgent"
        self.page = MissionControlPage() if os.getenv("MISSION_CONTROL_USE_LEGACY_UI") == "1" else MissionControlPageV3()
        self.setCentralWidget(self.page)

        timer_interval_ms = self.live_observation.config.flush_ms if self.live_observation.enabled else max(refresh_ms, 5000)
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.refresh)
        self.timer.start(timer_interval_ms)
        self.orphan_cleanup_timer = QTimer(self)
        self.orphan_cleanup_timer.timeout.connect(self._hide_orphan_top_level_widgets)
        self.orphan_cleanup_timer.start(250)
        self.refresh()

    def refresh(self) -> None:
        if self._refreshing:
            return
        self._refreshing = True
        try:
            snapshot = self.reader.snapshot()
            self.apply_snapshot(snapshot)
        except Exception as exc:
            self.page.update_view(MissionControlViewModel.fallback(str(exc)))
        finally:
            self._hide_orphan_top_level_widgets()
            self._refreshing = False

    def apply_snapshot(self, snapshot: MissionControlSnapshot) -> None:
        model = MissionControlViewModel.from_snapshot(snapshot)
        overlay = self.live_observation.overlay() if self.live_observation.enabled else self.v4_adapter.overlay()
        model = model.with_v4_overlay(overlay)
        current = self.page.profile.agent_selector.currentData()
        if current:
            self._selected_agent_id = str(current)
        model = model.with_selected_agent(self._selected_agent_id)
        self.page.update_view(model)

    def closeEvent(self, event) -> None:  # type: ignore[override]
        self.timer.stop()
        self.orphan_cleanup_timer.stop()
        self.live_observation.stop()
        super().closeEvent(event)

    def showEvent(self, event) -> None:  # type: ignore[override]
        super().showEvent(event)
        QTimer.singleShot(0, self._hide_orphan_top_level_widgets)
        QTimer.singleShot(50, self._hide_orphan_top_level_widgets)
        QTimer.singleShot(250, self._hide_orphan_top_level_widgets)

    @staticmethod
    def _ensure_app_style() -> None:
        app = QApplication.instance()
        if app is None:
            return
        if not app.styleSheet():
            configure_mission_control_font(app)
            app.setStyleSheet(MISSION_CONTROL_QSS)

    def _hide_orphan_top_level_widgets(self) -> None:
        app = QApplication.instance()
        if app is None:
            return
        for widget in app.topLevelWidgets():
            if widget is self or not widget.isVisible():
                continue
            if widget.windowType() not in {
                Qt.WindowType.Widget,
                Qt.WindowType.Window,
                Qt.WindowType.Dialog,
                Qt.WindowType.Tool,
            }:
                continue
            widget.hide()
            widget.setWindowFlag(Qt.WindowType.Widget, True)
            widget.setParent(disposal_parent())
