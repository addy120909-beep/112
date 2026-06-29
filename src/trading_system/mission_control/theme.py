from __future__ import annotations

from pathlib import Path

from PySide6.QtGui import QFont, QFontDatabase
from PySide6.QtWidgets import QApplication


def configure_mission_control_font(app: QApplication) -> None:
    font_paths = [
        Path(r"C:\Windows\Fonts\msyh.ttc"),
        Path(r"C:\Windows\Fonts\msyhbd.ttc"),
        Path(r"C:\Windows\Fonts\simhei.ttf"),
        Path(r"C:\Windows\Fonts\simsun.ttc"),
        Path(r"C:\Windows\Fonts\Deng.ttf"),
    ]
    for path in font_paths:
        if path.exists():
            QFontDatabase.addApplicationFont(str(path))
    app.setFont(QFont("Microsoft YaHei", 10))


MISSION_CONTROL_QSS = """
QWidget {
    background: #f4faff;
    color: #11233d;
    font-family: "Microsoft YaHei", "Segoe UI", Arial;
    font-size: 13px;
}

QLabel {
    background: transparent;
}

QWidget#MissionControlRoot {
    background: qlineargradient(
        x1: 0, y1: 0, x2: 1, y2: 1,
        stop: 0 #fbfdff,
        stop: 0.45 #f1f8ff,
        stop: 1 #f9fcff
    );
}

QFrame#TopStatusBar,
QFrame#GlassPanel,
QFrame#V3Panel,
QFrame#MetricCard,
QFrame#V3MetricCard,
QFrame#SceneCard,
QFrame#V3SceneCard,
QFrame#PositionCard,
QFrame#WatchCard,
QFrame#NarrativeQuote,
QFrame#TimelineCard,
QFrame#ChipFrame {
    background: rgba(255, 255, 255, 226);
    border: 1px solid #c7ddfb;
    border-radius: 7px;
}

QFrame#V3Panel {
    background: rgba(255, 255, 255, 242);
    border: 1px solid #b8d9ff;
    border-radius: 12px;
}

QFrame#V3Panel[stage="true"] {
    border: 1px solid #8bc4ff;
    background: rgba(255, 255, 255, 248);
}

QFrame#V3MetricCard,
QFrame#V3SceneCard {
    background: #fcfeff;
    border: 1px solid #cfe4ff;
    border-radius: 9px;
}

QFrame#V3SceneCard[active="true"] {
    border: 1px solid #1d7cff;
    background: #f0f7ff;
}

QFrame#TopStatusBar {
    border: 1px solid #b7d4fb;
    background: rgba(255, 255, 255, 238);
}

QFrame#GlassPanel[accent="true"] {
    border-left: 3px solid #1d7cff;
}

QFrame#SceneCard[active="true"],
QFrame#TimelineCard[active="true"],
QFrame#PositionCard[active="true"] {
    border: 1px solid #1d7cff;
    background: #f7fbff;
}

QLabel#AppTitle {
    color: #10213b;
    font-size: 18px;
    font-weight: 900;
}

QLabel#PanelTitle {
    color: #10213b;
    font-size: 15px;
    font-weight: 900;
}

QLabel#PanelSubtitle,
QLabel#MutedText,
QLabel#MetricLabel,
QLabel#SmallText {
    color: #607089;
}

QLabel#PanelSubtitle {
    font-size: 12px;
}

QLabel#MetricLabel {
    font-size: 12px;
    font-weight: 700;
}

QLabel#MetricValue {
    color: #0f2342;
    font-size: 14px;
    font-weight: 900;
}

QLabel#HeroValue {
    color: #0f2342;
    font-size: 18px;
    font-weight: 900;
}

QLabel#V3MetricValue {
    color: #08224a;
    font-size: 17px;
    font-weight: 900;
}

QLabel#V3CardTitle {
    color: #10213b;
    font-size: 13px;
    font-weight: 900;
}

QLabel#V3BodyText {
    color: #334866;
    font-size: 12px;
    font-weight: 650;
    line-height: 145%;
}

QLabel#V3AccentMark {
    color: #1d7cff;
    font-size: 16px;
    font-weight: 900;
}

QLabel#NarrativeText {
    color: #172b4d;
    font-size: 15px;
    font-weight: 700;
    line-height: 150%;
}

QLabel#QuoteMark {
    color: #64a8ff;
    font-size: 30px;
    font-weight: 900;
}

QLabel#ChipText,
QLabel#Badge,
QLabel#SourceBadge,
QLabel#ModeBadge,
QLabel#MiniBadge,
QLabel#IconButton {
    border: 1px solid #c7ddfb;
    border-radius: 6px;
    padding: 2px 7px;
    background: #f8fbff;
    color: #1f4778;
    font-size: 12px;
    font-weight: 800;
}

QLabel#SourceBadge {
    padding: 3px 9px;
    font-size: 12px;
    border-radius: 7px;
}

QLabel#ModeBadge {
    padding: 3px 8px;
    background: #f6f8fb;
    color: #536276;
}

QLabel#IconButton {
    padding: 0px;
    font-size: 17px;
    font-weight: 900;
    border-radius: 6px;
}

QLabel#MiniBadge {
    padding: 1px 5px;
    font-size: 11px;
    border-radius: 5px;
}

QLabel#AgentChip {
    border: 1px solid #c7ddfb;
    border-radius: 6px;
    padding: 3px 8px;
    background: #f8fbff;
    color: #1f4778;
    font-size: 12px;
    font-weight: 850;
}

QLabel#AgentChip[selected="true"] {
    color: #ffffff;
    background: #1d7cff;
    border-color: #1d7cff;
}

QLabel#V3Avatar {
    color: #1d7cff;
    background: qlineargradient(
        x1: 0, y1: 0, x2: 1, y2: 1,
        stop: 0 #e7f7ff,
        stop: 0.5 #f7fbff,
        stop: 1 #dbeafe
    );
    border: 1px solid #9fc8ff;
    border-radius: 14px;
    font-size: 28px;
    font-weight: 900;
}

QComboBox#AgentSelector {
    background: #f8fbff;
    border: 1px solid #9fc8ff;
    border-radius: 7px;
    padding: 5px 10px;
    color: #0f2342;
    font-size: 13px;
    font-weight: 800;
}

QTabWidget#RightMonitorTabs::pane {
    border: 1px solid #b7d4fb;
    border-radius: 8px;
    background: #f8fbff;
    padding: 4px;
}

QTabBar::tab {
    background: #edf4ff;
    border: 1px solid #b7d4fb;
    border-bottom: none;
    border-top-left-radius: 7px;
    border-top-right-radius: 7px;
    padding: 6px 12px;
    color: #175cd3;
    font-weight: 900;
}

QTabBar::tab:selected {
    background: #ffffff;
    color: #0f2342;
}

QLabel#Badge[tone="positive"],
QLabel#MetricValue[tone="positive"],
QLabel#HeroValue[tone="positive"] {
    color: #039855;
}

QLabel#Badge[tone="warning"],
QLabel#MetricValue[tone="warning"],
QLabel#HeroValue[tone="warning"] {
    color: #c57905;
}

QLabel#Badge[tone="negative"],
QLabel#MetricValue[tone="negative"],
QLabel#HeroValue[tone="negative"] {
    color: #d92d20;
}

QLabel#Badge[tone="primary"],
QLabel#MetricValue[tone="primary"],
QLabel#HeroValue[tone="primary"] {
    color: #1264d8;
}

QLabel#Badge[tone="audit"],
QLabel#SourceBadge[tone="audit"],
QLabel#ModeBadge[tone="audit"],
QLabel#MiniBadge[tone="audit"] {
    color: #475467;
    background: #f6f8fb;
    border-color: #ccd5e1;
}

QLabel#SourceBadge[tone="live"],
QLabel#MiniBadge[tone="live"],
QLabel#Badge[tone="live"] {
    color: #026aa2;
    background: #e7f7ff;
    border-color: #75caff;
}

QLabel#SourceBadge[tone="replay"],
QLabel#MiniBadge[tone="replay"],
QLabel#Badge[tone="replay"] {
    color: #175cd3;
    background: #edf4ff;
    border-color: #b2ccff;
}

QLabel#SourceBadge[tone="degraded"],
QLabel#MiniBadge[tone="degraded"],
QLabel#Badge[tone="degraded"],
QLabel#SourceBadge[tone="stale"],
QLabel#MiniBadge[tone="stale"],
QLabel#Badge[tone="stale"],
QLabel#SourceBadge[tone="reconnecting"],
QLabel#MiniBadge[tone="reconnecting"],
QLabel#Badge[tone="reconnecting"],
QLabel#SourceBadge[tone="connecting"],
QLabel#MiniBadge[tone="connecting"],
QLabel#Badge[tone="connecting"] {
    color: #b54708;
    background: #fff7e8;
    border-color: #f7c56a;
}

QLabel#SourceBadge[tone="fallback"],
QLabel#MiniBadge[tone="fallback"],
QLabel#Badge[tone="fallback"],
QLabel#SourceBadge[tone="local"],
QLabel#MiniBadge[tone="local"],
QLabel#Badge[tone="local"],
QLabel#SourceBadge[tone="snapshot"],
QLabel#MiniBadge[tone="snapshot"],
QLabel#Badge[tone="snapshot"],
QLabel#SourceBadge[tone="missing"],
QLabel#MiniBadge[tone="missing"],
QLabel#Badge[tone="missing"],
QLabel#SourceBadge[tone="disconnected"],
QLabel#MiniBadge[tone="disconnected"],
QLabel#Badge[tone="disconnected"] {
    color: #536276;
    background: #f8fafc;
    border-color: #cbd5e1;
}

QLabel#SourceBadge[tone="error"],
QLabel#MiniBadge[tone="error"],
QLabel#Badge[tone="error"] {
    color: #b42318;
    background: #fff1f0;
    border-color: #f4a7a0;
}

QProgressBar {
    background: #e6f1ff;
    border: 1px solid #cfe1f8;
    border-radius: 5px;
    height: 6px;
    text-align: center;
    color: transparent;
}

QProgressBar::chunk {
    border-radius: 5px;
    background: qlineargradient(
        x1: 0, y1: 0, x2: 1, y2: 0,
        stop: 0 #1d7cff,
        stop: 1 #42d5ff
    );
}

QScrollArea {
    background: transparent;
    border: none;
}

QScrollBar:horizontal, QScrollBar:vertical {
    background: #eaf3ff;
    border: none;
    margin: 2px;
}

QScrollBar:vertical {
    width: 8px;
}

QScrollBar:horizontal {
    height: 8px;
}

QScrollBar::handle:vertical,
QScrollBar::handle:horizontal {
    background: #a9c8ed;
    border-radius: 4px;
}

QScrollBar::handle:vertical:hover,
QScrollBar::handle:horizontal:hover {
    background: #1d7cff;
}
"""
