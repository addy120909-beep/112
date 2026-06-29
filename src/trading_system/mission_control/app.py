from __future__ import annotations

import sys

from PySide6.QtWidgets import QApplication

from trading_system.mission_control.theme import MISSION_CONTROL_QSS, configure_mission_control_font
from trading_system.mission_control.window import MissionControlWindow


def _configure_font(app: QApplication) -> None:
    configure_mission_control_font(app)


def main() -> int:
    app = QApplication(sys.argv)
    _configure_font(app)
    app.setStyleSheet(MISSION_CONTROL_QSS)
    window = MissionControlWindow()
    window.showMaximized()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
