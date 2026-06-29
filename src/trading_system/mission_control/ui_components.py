from __future__ import annotations

import math
from typing import Iterable

from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import (
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QProgressBar,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from trading_system.mission_control.agent_directory import AgentProfile
from trading_system.mission_control.source_labels import (
    format_audit_label,
    format_event_type_label,
    format_source_label,
    readable_value,
    source_tone,
    summarize_text,
)


_DISPOSAL_PARENT: QWidget | None = None


def disposal_parent() -> QWidget:
    global _DISPOSAL_PARENT
    if _DISPOSAL_PARENT is None:
        _DISPOSAL_PARENT = QWidget()
        _DISPOSAL_PARENT.setObjectName("MissionControlHiddenDisposalParent")
        _DISPOSAL_PARENT.hide()
    return _DISPOSAL_PARENT


def apply_tone(widget: QWidget, tone: str) -> None:
    widget.setProperty("tone", tone)
    widget.style().unpolish(widget)
    widget.style().polish(widget)


def clear_layout(layout: QHBoxLayout | QVBoxLayout | QGridLayout) -> None:
    while layout.count():
        item = layout.takeAt(0)
        widget = item.widget()
        child = item.layout()
        if widget is not None:
            widget.hide()
            widget.setWindowFlag(Qt.WindowType.Widget, True)
            widget.setParent(disposal_parent())
            widget.deleteLater()
        elif child is not None:
            clear_layout(child)


def create_wrapped_label(text: object, max_lines: int | None = None, tooltip: bool = True, object_name: str = "V3BodyText") -> QLabel:
    full = readable_value(text, "暂无数据")
    label = QLabel(summarize_text(full, limit=120 if max_lines is None else max(36, max_lines * 42)))
    label.setObjectName(object_name)
    label.setWordWrap(True)
    if max_lines is not None:
        label.setMinimumHeight(max(18, min(max_lines, 2) * 18))
        label.setMaximumHeight(max(24, max_lines * 24))
    if tooltip:
        label.setToolTip(full)
    return label


def create_source_badge(source_label: str | None) -> QLabel:
    label = QLabel(format_source_label(source_label))
    label.setObjectName("SourceBadge")
    label.setToolTip(str(source_label or "MISSING"))
    apply_tone(label, source_tone(source_label))
    return label


def create_hidden_label(text: object) -> QLabel:
    label = QLabel(str(text or ""))
    label.setVisible(False)
    return label


def create_status_chip(label: str, kind: str = "primary") -> QLabel:
    chip = QLabel(label)
    chip.setObjectName("ModeBadge")
    chip.setWordWrap(False)
    apply_tone(chip, kind)
    return chip


class V3IconButton(QLabel):
    def __init__(self, text: str, tooltip: str, kind: str = "primary") -> None:
        super().__init__(text)
        self.setObjectName("IconButton")
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setToolTip(tooltip)
        self.setFixedSize(40, 40)
        apply_tone(self, kind)


class V3MissionLogo(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self.setObjectName("V3MissionLogo")
        self.setMinimumSize(30, 30)
        self.setMaximumSize(36, 36)
        self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)

    def paintEvent(self, _event) -> None:  # type: ignore[override]
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.fillRect(self.rect(), QColor(255, 255, 255, 0))
        color = QColor("#1d7cff")
        pale = QColor("#a9d7ff")
        w = self.width()
        h = self.height()
        painter.setPen(Qt.PenStyle.NoPen)
        for index, height_ratio in enumerate([0.72, 0.92, 0.66]):
            left = 6 + index * 9
            top = int(h * (1 - height_ratio) / 2)
            path = QPainterPath()
            path.moveTo(left, top + 3)
            path.lineTo(left + 7, top)
            path.lineTo(left + 7, h - top - 4)
            path.lineTo(left, h - top - 1)
            path.closeSubpath()
            painter.fillPath(path, color if index != 1 else QColor("#0ea5e9"))
        painter.setPen(QPen(pale, 1))
        painter.drawLine(5, h - 7, w - 5, h - 7)


class V3AiAvatar(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self.setObjectName("V3AiAvatar")
        self.setMinimumSize(96, 118)
        self.setMaximumSize(104, 128)
        self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)

    def paintEvent(self, _event) -> None:  # type: ignore[override]
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.fillRect(self.rect(), QColor(255, 255, 255, 0))
        rect = self.rect().adjusted(6, 6, -6, -6)
        painter.setPen(QPen(QColor("#9fc8ff"), 1))
        painter.setBrush(QColor("#f1f9ff"))
        painter.drawRoundedRect(rect, 14, 14)

        cx = rect.left() + rect.width() / 2
        painter.setPen(QPen(QColor("#1d7cff"), 2))
        painter.setBrush(QColor(29, 124, 255, 22))
        painter.drawEllipse(QPointF(cx, rect.top() + 52), 30, 38)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawLine(int(cx - 18), rect.top() + 86, int(cx + 20), rect.top() + 86)
        painter.drawLine(int(cx - 10), rect.top() + 86, int(cx - 20), rect.top() + 103)
        painter.drawLine(int(cx + 10), rect.top() + 86, int(cx + 20), rect.top() + 103)

        painter.setPen(QPen(QColor("#1d7cff"), 1))
        nodes = [
            (40, 34), (58, 32), (49, 49), (67, 53), (36, 63), (55, 72), (67, 82), (44, 88)
        ]
        origin_x = rect.left()
        origin_y = rect.top()
        for start, end in [(0, 2), (1, 2), (2, 3), (2, 4), (4, 5), (5, 6), (5, 7)]:
            painter.drawLine(origin_x + nodes[start][0], origin_y + nodes[start][1], origin_x + nodes[end][0], origin_y + nodes[end][1])
        painter.setBrush(QColor("#1d7cff"))
        for x, y in nodes:
            painter.drawEllipse(QPointF(origin_x + x, origin_y + y), 2.3, 2.3)
        painter.setPen(QPen(QColor("#75caff"), 1))
        painter.drawText(rect.adjusted(0, rect.height() - 22, 0, -4), Qt.AlignmentFlag.AlignCenter, "AI")


class V3CircularGauge(QWidget):
    def __init__(self, label: str, value: object, progress: int, tone: str = "primary") -> None:
        super().__init__()
        self.label = str(label)
        self.value = str(value)
        self.progress = max(0, min(100, int(progress)))
        self.tone = tone
        self.setMinimumSize(76, 78)
        self.setMaximumHeight(82)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

    def paintEvent(self, _event) -> None:  # type: ignore[override]
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.fillRect(self.rect(), QColor(255, 255, 255, 0))
        center = QPointF(self.width() / 2, 28)
        radius = 20
        color = QColor("#12b76a" if self.tone in {"positive", "live"} else "#f59e0b" if self.tone == "warning" else "#1d7cff")
        painter.setPen(QPen(QColor("#d8e9ff"), 5, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        painter.drawArc(int(center.x() - radius), int(center.y() - radius), radius * 2, radius * 2, 35 * 16, 290 * 16)
        painter.setPen(QPen(color, 5, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        painter.drawArc(int(center.x() - radius), int(center.y() - radius), radius * 2, radius * 2, 215 * 16, int(-290 * self.progress / 100) * 16)
        painter.setPen(QPen(QColor("#10213b"), 1))
        painter.drawText(0, 20, self.width(), 18, Qt.AlignmentFlag.AlignCenter, self.value)
        painter.setPen(QPen(QColor("#607089"), 1))
        painter.drawText(0, 58, self.width(), 16, Qt.AlignmentFlag.AlignCenter, summarize_text(self.label, limit=5))


class V3SceneThumbnail(QWidget):
    def __init__(self, tone: str = "primary") -> None:
        super().__init__()
        self.tone = tone
        self.setMinimumSize(48, 62)
        self.setMaximumWidth(64)
        self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)

    def paintEvent(self, _event) -> None:  # type: ignore[override]
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = self.rect().adjusted(2, 2, -2, -2)
        base = QColor("#dbeafe")
        accent = QColor("#1d7cff" if self.tone not in {"warning", "negative"} else "#f59e0b")
        painter.setPen(QPen(QColor("#b9d8ff"), 1))
        painter.setBrush(base)
        painter.drawRoundedRect(rect, 7, 7)
        painter.setPen(QPen(accent, 2))
        path = QPainterPath()
        path.moveTo(rect.left() + 8, rect.bottom() - 14)
        path.lineTo(rect.left() + 21, rect.top() + 31)
        path.lineTo(rect.left() + 34, rect.bottom() - 21)
        path.lineTo(rect.right() - 8, rect.top() + 16)
        painter.drawPath(path)
        painter.setBrush(QColor(255, 255, 255, 170))
        painter.setPen(QPen(QColor("#75caff"), 1))
        for x in [rect.left() + 15, rect.left() + 31, rect.left() + 45]:
            painter.drawEllipse(QPointF(x, rect.top() + 16), 3, 3)


class V3PlaybackWaveform(QWidget):
    def __init__(self, tone: str = "primary") -> None:
        super().__init__()
        self.tone = tone
        self.setMinimumHeight(26)
        self.setMaximumHeight(34)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

    def paintEvent(self, _event) -> None:  # type: ignore[override]
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.fillRect(self.rect(), QColor(255, 255, 255, 0))
        rect = self.rect().adjusted(4, 3, -4, -3)
        baseline = rect.center().y()
        color = QColor("#1d7cff" if self.tone != "warning" else "#f59e0b")
        pale = QColor("#b9d8ff")
        painter.setPen(QPen(pale, 1))
        painter.drawLine(rect.left(), baseline, rect.right(), baseline)
        painter.setPen(QPen(color, 2, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        steps = 34
        spacing = max(4, rect.width() / steps)
        for index in range(steps):
            x = int(rect.left() + index * spacing)
            amp = 3 + abs(math.sin(index * 0.75)) * 10 + (index % 5) * 0.9
            painter.drawLine(x, int(baseline - amp), x, int(baseline + amp))


def create_section_title(title: str, right_text: str | None = None) -> QWidget:
    host = QWidget()
    layout = QHBoxLayout(host)
    layout.setContentsMargins(0, 0, 0, 0)
    layout.setSpacing(6)
    marker = QLabel("▌")
    marker.setObjectName("V3AccentMark")
    apply_tone(marker, "primary")
    title_label = QLabel(title)
    title_label.setObjectName("PanelTitle")
    layout.addWidget(marker)
    layout.addWidget(title_label)
    layout.addStretch(1)
    if right_text:
        right = QLabel(right_text)
        right.setObjectName("PanelSubtitle")
        layout.addWidget(right)
    return host


class V3Panel(QFrame):
    def __init__(self, title: str, source_label: str | None = None, subtitle: str | None = None) -> None:
        super().__init__()
        self.setObjectName("V3Panel")
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)
        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(13, 11, 13, 11)
        self.layout.setSpacing(9)
        header = QHBoxLayout()
        header.setContentsMargins(0, 0, 0, 0)
        header.setSpacing(7)
        header.addWidget(create_section_title(title))
        header.addStretch(1)
        if subtitle:
            sub = QLabel(subtitle)
            sub.setObjectName("PanelSubtitle")
            header.addWidget(sub)
        if source_label:
            header.addWidget(create_source_badge(source_label))
        self.layout.addLayout(header)


def create_panel(title: str, source_label: str | None = None, subtitle: str | None = None) -> V3Panel:
    return V3Panel(title, source_label, subtitle)


class V3MetricCard(QFrame):
    def __init__(
        self,
        title: str,
        value: object,
        subtitle: object | None = None,
        source_label: str | None = None,
        status: str | None = None,
        progress: int | None = None,
    ) -> None:
        super().__init__()
        self.setObjectName("V3MetricCard")
        self.setMinimumHeight(58)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)
        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(9, 6, 9, 6)
        self.layout.setSpacing(3)
        top = QHBoxLayout()
        top.setContentsMargins(0, 0, 0, 0)
        self.title_label = QLabel(title)
        self.title_label.setObjectName("MetricLabel")
        top.addWidget(self.title_label)
        top.addStretch(1)
        if source_label:
            top.addWidget(create_source_badge(source_label))
        self.layout.addLayout(top)
        self.value_label = QLabel(summarize_text(value, "暂无数据", 62))
        self.value_label.setObjectName("V3MetricValue")
        self.value_label.setWordWrap(True)
        self.value_label.setMinimumHeight(22)
        self.value_label.setToolTip(str(value))
        if status:
            apply_tone(self.value_label, status)
        self.layout.addWidget(self.value_label)
        self.subtitle_label = create_wrapped_label(subtitle or "", max_lines=2, object_name="SmallText")
        self.subtitle_label.setVisible(bool(subtitle))
        self.layout.addWidget(self.subtitle_label)
        self.progress = None
        if progress is not None:
            self.progress = QProgressBar()
            self.progress.setRange(0, 100)
            self.progress.setValue(max(0, min(100, progress)))
            self.layout.addWidget(self.progress)

    def update_values(
        self,
        value: object,
        subtitle: object | None = None,
        status: str | None = None,
        progress: int | None = None,
    ) -> None:
        self.value_label.setText(summarize_text(value, "暂无数据", 62))
        self.value_label.setToolTip(str(value))
        if subtitle is not None:
            self.subtitle_label.setText(summarize_text(subtitle, limit=84))
            self.subtitle_label.setToolTip(str(subtitle))
            self.subtitle_label.setVisible(bool(subtitle))
        if status:
            apply_tone(self.value_label, status)
        if self.progress is not None and progress is not None:
            self.progress.setValue(max(0, min(100, progress)))


def create_metric_card(
    title: str,
    value: object,
    subtitle: object | None = None,
    source_label: str | None = None,
    status: str | None = None,
    progress: int | None = None,
) -> V3MetricCard:
    return V3MetricCard(title, value, subtitle, source_label, status, progress)


def create_agent_chip(agent: AgentProfile, selected: bool = False) -> QLabel:
    chip = QLabel(agent.short_name)
    chip.setObjectName("AgentChip")
    chip.setToolTip(f"{agent.display_name} · {agent.agent_id}\n{agent.role}")
    chip.setProperty("selected", "true" if selected else "false")
    apply_tone(chip, "primary" if selected else "snapshot")
    return chip


class V3Sparkline(QWidget):
    def __init__(self, points: Iterable[float] | None = None, tone: str = "primary") -> None:
        super().__init__()
        self.points = list(points or [])
        self.tone = tone
        self.setMinimumHeight(28)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)

    def set_points(self, points: Iterable[float], tone: str = "primary") -> None:
        self.points = list(points)
        self.tone = tone
        self.update()

    def paintEvent(self, _event) -> None:  # type: ignore[override]
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.fillRect(self.rect(), QColor(255, 255, 255, 0))
        if len(self.points) < 2:
            return
        color = QColor("#14b8a6" if self.tone in {"positive", "live"} else "#d97706" if self.tone == "warning" else "#1d7cff")
        width = max(1, self.width() - 8)
        height = max(1, self.height() - 8)
        minimum = min(self.points)
        maximum = max(self.points)
        span = max(maximum - minimum, 1e-9)
        path = QPainterPath()
        for index, value in enumerate(self.points):
            x = 4 + width * index / max(1, len(self.points) - 1)
            y = 4 + height - ((value - minimum) / span) * height
            if index == 0:
                path.moveTo(QPointF(x, y))
            else:
                path.lineTo(QPointF(x, y))
        painter.setPen(QPen(QColor("#d7e9ff"), 1))
        painter.drawLine(4, self.height() // 2, self.width() - 4, self.height() // 2)
        painter.setPen(QPen(color, 2))
        painter.drawPath(path)


class V3MarketChart(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self.points: list[float] = []
        self.tone = "primary"
        self.chart_is_fallback = False
        self.setMinimumHeight(170)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

    def set_points(self, points: Iterable[float], tone: str) -> None:
        self.points = list(points)
        self.tone = tone
        self.update()

    def paintEvent(self, _event) -> None:  # type: ignore[override]
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.fillRect(self.rect(), QColor(255, 255, 255, 0))
        rect = self.rect().adjusted(18, 12, -48, -30)
        painter.setPen(QPen(QColor("#dbeafe"), 1))
        for row in range(5):
            y = rect.top() + row * rect.height() / 4
            painter.drawLine(rect.left(), int(y), rect.right(), int(y))
        for col in range(6):
            x = rect.left() + col * rect.width() / 5
            painter.drawLine(int(x), rect.top(), int(x), rect.bottom())
        painter.setPen(QPen(QColor("#8aa4c2"), 1))
        for index, label in enumerate(["64,000", "60,000", "56,000"]):
            y = rect.top() + index * rect.height() / 2
            painter.drawText(rect.right() + 8, int(y) - 6, 42, 18, Qt.AlignmentFlag.AlignLeft, label)
        for index, label in enumerate(["06-27 00:00", "06-27 12:00", "06-28 00:00", "06-28 12:00"]):
            x = rect.left() + index * rect.width() / 3
            painter.drawText(int(x) - 18, rect.bottom() + 11, 82, 16, Qt.AlignmentFlag.AlignLeft, label)
        if len(self.points) < 2:
            painter.setPen(QPen(QColor("#1d7cff"), 2))
            painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, "回退图形 / 非实时行情")
            return
        minimum = min(self.points)
        maximum = max(self.points)
        average = sum(self.points) / len(self.points)
        span = max(maximum - minimum, abs(average) * 0.025, 1e-9)
        center = average
        main = QPainterPath()
        ema_fast = QPainterPath()
        ema_slow = QPainterPath()
        mapped: list[QPointF] = []
        for index, value in enumerate(self.points):
            x = rect.left() + rect.width() * index / max(1, len(self.points) - 1)
            y = rect.center().y() - ((value - center) / span) * rect.height() * 0.42
            fast_y = y + math.sin(index / 3) * 8
            slow_y = y + 22
            point = QPointF(x, y)
            mapped.append(point)
            if index == 0:
                main.moveTo(point)
                ema_fast.moveTo(QPointF(x, fast_y))
                ema_slow.moveTo(QPointF(x, slow_y))
            else:
                main.lineTo(point)
                ema_fast.lineTo(QPointF(x, fast_y))
                ema_slow.lineTo(QPointF(x, slow_y))
        candle_pen_up = QPen(QColor("#14b8a6"), 2)
        candle_pen_down = QPen(QColor("#ef4444"), 2)
        wick_pen = QPen(QColor("#94a3b8"), 1)
        painter.setPen(wick_pen)
        step = max(1, len(mapped) // 18)
        for index in range(0, len(mapped), step):
            point = mapped[index]
            previous_y = mapped[max(0, index - 1)].y()
            up = point.y() <= previous_y
            painter.setPen(candle_pen_up if up else candle_pen_down)
            painter.drawLine(int(point.x()), int(point.y() - 10), int(point.x()), int(point.y() + 10))
            painter.drawLine(int(point.x() - 4), int(point.y()), int(point.x() + 4), int(point.y()))
        painter.setPen(QPen(QColor("#14b8a6"), 2))
        painter.drawPath(main)
        painter.setPen(QPen(QColor("#1d7cff"), 2))
        painter.drawPath(ema_fast)
        painter.setPen(QPen(QColor("#f59e0b"), 1))
        painter.drawPath(ema_slow)


def create_scene_card(scene: object) -> QFrame:
    card = QFrame()
    card.setObjectName("V3SceneCard")
    card.setProperty("active", "true" if getattr(scene, "active", False) else "false")
    card.setMinimumWidth(240)
    card.setMaximumWidth(270)
    card.setMinimumHeight(124)
    card.setMaximumHeight(128)
    card.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)
    layout = QVBoxLayout(card)
    layout.setContentsMargins(10, 7, 10, 7)
    layout.setSpacing(3)
    top = QHBoxLayout()
    badge = create_status_chip(str(getattr(scene, "badge", "观察")), getattr(scene, "tone", "primary"))
    source = create_source_badge(getattr(scene, "source_label", "MISSING"))
    internal = create_hidden_label(getattr(scene, "source_label", "MISSING"))
    time = QLabel(str(getattr(scene, "time", "--")))
    time.setObjectName("MetricLabel")
    top.addWidget(badge)
    top.addWidget(source)
    top.addWidget(internal)
    top.addStretch(1)
    top.addWidget(time)
    layout.addLayout(top)
    content = QHBoxLayout()
    content.setSpacing(8)
    content.addWidget(V3SceneThumbnail(getattr(scene, "tone", "primary")))
    text_stack = QVBoxLayout()
    text_stack.setSpacing(3)
    title = QLabel(summarize_text(getattr(scene, "title", "事件"), "事件", 32))
    title.setObjectName("V3CardTitle")
    title.setWordWrap(True)
    title.setMinimumHeight(20)
    title.setMaximumHeight(26)
    title.setToolTip(str(getattr(scene, "title", "")))
    text_stack.addWidget(title)
    body = create_wrapped_label(getattr(scene, "body", ""), max_lines=2)
    text_stack.addWidget(body)
    content.addLayout(text_stack, stretch=1)
    layout.addLayout(content)
    audit_marker = str(getattr(scene, "audit_marker", "") or "")
    if audit_marker:
        layout.addWidget(create_status_chip(format_audit_label(audit_marker), "audit"))
    layout.addStretch(1)
    return card


def format_event_type_label_for_ui(event_type: str | None) -> str:
    return format_event_type_label(event_type)
