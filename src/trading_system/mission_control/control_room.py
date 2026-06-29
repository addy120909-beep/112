from __future__ import annotations

import math
from typing import Iterable

from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QColor, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import (
    QComboBox,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QProgressBar,
    QScrollArea,
    QSizePolicy,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from trading_system.mission_control.view_model import (
    BehaviorView,
    CounterfactualView,
    CouncilView,
    EpisodeView,
    ExceptionView,
    LearningView,
    MarketView,
    MissionControlViewModel,
    NarrativeView,
    PositionView,
    RiskView,
    StatusItem,
    TimelineStep,
    VitalItem,
    WatchSymbol,
    source_badge_text,
    source_tone as view_source_tone,
)
from trading_system.mission_control.ui_components import disposal_parent


def _set_tone(widget: QWidget, tone: str) -> None:
    widget.setProperty("tone", tone)
    widget.style().unpolish(widget)
    widget.style().polish(widget)


def _clear_layout(layout: QHBoxLayout | QVBoxLayout | QGridLayout) -> None:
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
            _clear_layout(child)


def _short(text: str, limit: int = 78) -> str:
    value = str(text or "").replace("\n", " ").strip()
    return value if len(value) <= limit else value[: limit - 3] + "..."


def _badge(text: str, tone: str = "primary", object_name: str = "Badge") -> QLabel:
    label = QLabel(text)
    label.setObjectName(object_name)
    label.setWordWrap(False)
    label.setToolTip(text)
    _set_tone(label, tone)
    return label


def _hidden_text(text: str) -> QLabel:
    label = QLabel(text)
    label.setVisible(False)
    return label


def _set_source_badge(badge: QLabel, internal: QLabel, source_text: str, source_label: str, tone: str) -> None:
    badge.setText(source_display_short(source_text))
    badge.setToolTip(f"{source_text}\n{source_label}")
    internal.setText(source_label)
    _set_tone(badge, tone)


def _label(text: str, object_name: str = "MutedText", wrap: bool = True) -> QLabel:
    label = QLabel(text)
    label.setObjectName(object_name)
    label.setWordWrap(wrap)
    return label


def _percent_int(value: str) -> int:
    try:
        number = float(str(value).replace("%", "").strip())
    except ValueError:
        return 0
    if number <= 1:
        number *= 100
    return max(0, min(100, int(round(number))))


def _conflict_level(percent: int) -> str:
    if percent >= 70:
        return "高"
    if percent >= 35:
        return "中"
    return "低"


def source_display_short(source_text: str) -> str:
    text = str(source_text or "")
    return text.split(" · ", 1)[0] if " · " in text else text


_SOURCE_LABEL_MARKERS = (
    "V4_LIVE_WS_EVENT",
    "V4_REPLAY_EVENT",
    "DEGRADED_CACHED",
    "LOCAL_EVENT_FILE",
    "REAL_PYTHON_SNAPSHOT",
    "FALLBACK",
    "MISSING",
    "DISCONNECTED",
    "CONNECTING",
    "RECONNECTING",
    "STALE",
    "ERROR",
)


def _visible_text(text: str) -> str:
    value = str(text or "").replace("\r", "").strip()
    replacements = {
        " V4 live V4_LIVE_WS_EVENT": "",
        " V4 replay V4_REPLAY_EVENT": "",
        " DEGRADED_CACHED": "",
        " LOCAL_EVENT_FILE": "",
        " REAL_PYTHON_SNAPSHOT": "",
        " FALLBACK": "",
        " MISSING": "",
        " DISCONNECTED": "",
        " CONNECTING": "",
        " RECONNECTING": "",
        " STALE": "",
        " ERROR": "",
    }
    for needle, replacement in replacements.items():
        value = value.replace(needle, replacement)
    for marker in _SOURCE_LABEL_MARKERS:
        value = value.replace(f" · {marker}", "")
    return value


def _visible_short(text: str, limit: int = 78) -> str:
    return _short(_visible_text(text), limit)


class GlassPanel(QFrame):
    def __init__(self, title: str = "", subtitle: str = "", accent: bool = False) -> None:
        super().__init__()
        self.setObjectName("GlassPanel")
        self.setProperty("accent", "true" if accent else "false")
        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(10, 8, 10, 8)
        self.layout.setSpacing(6)
        if title:
            header = QHBoxLayout()
            header.setContentsMargins(0, 0, 0, 0)
            header.setSpacing(7)
            marker = QLabel("▌")
            marker.setObjectName("Badge")
            _set_tone(marker, "primary")
            label = QLabel(title)
            label.setObjectName("PanelTitle")
            header.addWidget(marker)
            header.addWidget(label)
            header.addStretch(1)
            if subtitle:
                hint = QLabel(subtitle)
                hint.setObjectName("PanelSubtitle")
                header.addWidget(hint)
            self.layout.addLayout(header)


class MetricCard(QFrame):
    def __init__(self, label: str = "", value: str = "--", caption: str = "", progress: int | None = None) -> None:
        super().__init__()
        self.setObjectName("MetricCard")
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 6, 8, 6)
        layout.setSpacing(2)
        self.label = QLabel(label)
        self.label.setObjectName("MetricLabel")
        self.value = QLabel(_visible_text(value))
        self.value.setObjectName("MetricValue")
        self.value.setWordWrap(True)
        self.value.setToolTip(value)
        self.caption = QLabel(_visible_short(caption, 82))
        self.caption.setObjectName("SmallText")
        self.caption.setWordWrap(True)
        self.caption.setToolTip(caption)
        self.caption.setMaximumHeight(46)
        layout.addWidget(self.label)
        layout.addWidget(self.value)
        if progress is not None:
            self.progress = QProgressBar()
            self.progress.setRange(0, 100)
            self.progress.setValue(max(0, min(100, progress)))
            layout.addWidget(self.progress)
        else:
            self.progress = None
        layout.addWidget(self.caption)
        self.caption.setVisible(bool(caption))

    def update_item(self, item: StatusItem) -> None:
        self.label.setText(item.label)
        self.value.setText(_visible_short(item.value, 54))
        self.value.setToolTip(item.value)
        self.caption.setText(_visible_short(item.caption, 86))
        self.caption.setToolTip(item.caption)
        self.caption.setVisible(bool(item.caption))
        if self.progress is not None and item.progress is not None:
            self.progress.setValue(max(0, min(100, item.progress)))
        _set_tone(self.value, item.tone)


class SparklineWidget(QWidget):
    def __init__(self, points: Iterable[float] | None = None, tone: str = "primary") -> None:
        super().__init__()
        self.points = list(points or [])
        self.tone = tone
        self.setMinimumHeight(22)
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
        color = QColor("#039855" if self.tone == "positive" else "#d92d20" if self.tone == "negative" else "#1d7cff")
        width = max(1, self.width() - 4)
        height = max(1, self.height() - 6)
        minimum = min(self.points)
        maximum = max(self.points)
        span = max(1e-9, maximum - minimum)
        path = QPainterPath()
        for index, value in enumerate(self.points):
            x = 2 + width * index / max(1, len(self.points) - 1)
            y = 3 + height - ((value - minimum) / span) * height
            if index == 0:
                path.moveTo(QPointF(x, y))
            else:
                path.lineTo(QPointF(x, y))
        painter.setPen(QPen(QColor("#c9dcf5"), 1))
        painter.drawLine(2, self.height() // 2, self.width() - 2, self.height() // 2)
        painter.setPen(QPen(color, 2))
        painter.drawPath(path)


class MarketChart(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self.points: list[float] = []
        self.tone = "primary"
        self.chart_is_fallback = False
        self.setMinimumHeight(150)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

    def update_market(self, market: MarketView) -> None:
        self.points = market.chart_points
        self.tone = market.change_tone
        self.chart_is_fallback = market.chart_is_fallback
        self.update()

    def paintEvent(self, _event) -> None:  # type: ignore[override]
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = self.rect().adjusted(10, 8, -10, -12)
        painter.fillRect(self.rect(), QColor(255, 255, 255, 0))
        painter.setPen(QPen(QColor("#d9e8f8"), 1))
        for row in range(5):
            y = rect.top() + row * rect.height() / 4
            painter.drawLine(rect.left(), int(y), rect.right(), int(y))
        for col in range(6):
            x = rect.left() + col * rect.width() / 5
            painter.drawLine(int(x), rect.top(), int(x), rect.bottom())
        if len(self.points) < 2:
            return
        color = QColor("#16b195" if self.tone == "positive" else "#e25555" if self.tone == "negative" else "#1d7cff")
        minimum = min(self.points)
        maximum = max(self.points)
        average = sum(self.points) / len(self.points)
        span = max(maximum - minimum, abs(average) * 0.02, 1e-9)
        midpoint = (maximum + minimum) / 2
        chart_minimum = midpoint - span / 2
        path = QPainterPath()
        fill_path = QPainterPath()
        for index, value in enumerate(self.points):
            x = rect.left() + rect.width() * index / max(1, len(self.points) - 1)
            y = rect.bottom() - ((value - chart_minimum) / span) * rect.height()
            if index == 0:
                path.moveTo(QPointF(x, y))
                fill_path.moveTo(QPointF(x, rect.bottom()))
                fill_path.lineTo(QPointF(x, y))
            else:
                path.lineTo(QPointF(x, y))
                fill_path.lineTo(QPointF(x, y))
        fill_path.lineTo(QPointF(rect.right(), rect.bottom()))
        fill_path.closeSubpath()
        fill = QColor(color)
        fill.setAlpha(32)
        painter.fillPath(fill_path, fill)
        painter.setPen(QPen(color, 2))
        painter.drawPath(path)
        painter.setPen(QPen(QColor("#ffb35a"), 1))
        mid = rect.bottom() - rect.height() * 0.36
        painter.drawLine(rect.left(), int(mid), rect.right(), int(mid - 24))
        painter.setPen(QPen(QColor("#6aa8ff"), 1))
        upper = rect.bottom() - rect.height() * 0.55
        painter.drawLine(rect.left(), int(upper), rect.right(), int(upper - 14))
        if self.chart_is_fallback:
            painter.setPen(QPen(QColor("#b54708"), 1))
            painter.drawText(rect.adjusted(8, 8, -8, -8), Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft, "回退图形 / 非实时行情")


class AvatarWidget(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self.setMinimumSize(84, 84)
        self.setMaximumSize(96, 96)

    def paintEvent(self, _event) -> None:  # type: ignore[override]
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = self.width(), self.height()
        center = QPointF(w * 0.46, h * 0.46)
        painter.setPen(QPen(QColor("#c2ddff"), 1))
        painter.setBrush(QColor("#f8fbff"))
        painter.drawEllipse(center, min(w, h) * 0.36, min(w, h) * 0.36)
        for radius, alpha in [(42, 70), (30, 100), (18, 150)]:
            color = QColor("#1d7cff")
            color.setAlpha(alpha)
            painter.setPen(QPen(color, 1.4))
            painter.drawEllipse(center, radius, radius)
        painter.setPen(QPen(QColor("#1d7cff"), 1))
        for i in range(12):
            angle = i * math.pi / 6
            x1 = center.x() + math.cos(angle) * 16
            y1 = center.y() + math.sin(angle) * 16
            x2 = center.x() + math.cos(angle) * 43
            y2 = center.y() + math.sin(angle) * 43
            painter.drawLine(QPointF(x1, y1), QPointF(x2, y2))
        painter.setBrush(QColor("#42d5ff"))
        painter.setPen(Qt.PenStyle.NoPen)
        for i in range(9):
            angle = i * 0.85
            painter.drawEllipse(QPointF(center.x() + math.cos(angle) * 34, center.y() + math.sin(angle) * 28), 3, 3)
        painter.setPen(QPen(QColor("#7db7ff"), 2))
        painter.drawArc(18, 14, w - 36, h - 28, 40 * 16, 250 * 16)


class TopStatusBar(QFrame):
    def __init__(self) -> None:
        super().__init__()
        self.setObjectName("TopStatusBar")
        self.setFixedHeight(110)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 7, 12, 7)
        layout.setSpacing(6)
        top_row = QHBoxLayout()
        top_row.setSpacing(8)
        menu = QLabel("☰")
        menu.setObjectName("HeroValue")
        _set_tone(menu, "primary")
        logo = QLabel("M")
        logo.setObjectName("Badge")
        _set_tone(logo, "primary")
        self.title = QLabel("Mission Control | AI交易员观察台")
        self.title.setObjectName("AppTitle")
        top_row.addWidget(menu)
        top_row.addWidget(logo)
        top_row.addWidget(self.title, stretch=3)
        self.source_badge = _badge("Python快照", "snapshot", "SourceBadge")
        self.source_badge.setMinimumWidth(108)
        self.source_internal = _hidden_text("REAL_PYTHON_SNAPSHOT")
        self.mode_badge = _badge("只读观察 / Shadow / Audit-only", "audit", "ModeBadge")
        self.mode_badge.setMinimumWidth(170)
        top_row.addWidget(self.source_badge)
        top_row.addWidget(self.source_internal)
        top_row.addWidget(self.mode_badge)
        self.time = QLabel("--:--:--")
        self.time.setObjectName("HeroValue")
        self.date = QLabel("--")
        self.date.setObjectName("PanelSubtitle")
        clock = QVBoxLayout()
        clock.setSpacing(1)
        clock.addWidget(self.time, alignment=Qt.AlignmentFlag.AlignRight)
        clock.addWidget(self.date, alignment=Qt.AlignmentFlag.AlignRight)
        top_row.addLayout(clock)
        layout.addLayout(top_row)

        status_row = QHBoxLayout()
        status_row.setSpacing(8)
        self.items: dict[str, MetricCard] = {}
        for key, label in [
            ("stage", "当前阶段"),
            ("uptime", "运行时长"),
            ("mood", "市场情绪"),
            ("personality", "当前人格"),
            ("risk", "风险等级"),
            ("online", "在线状态"),
        ]:
            card = MetricCard(label, "--")
            card.setFixedHeight(54)
            card.setMinimumWidth(118)
            self.items[key] = card
            status_row.addWidget(card, stretch=1)
        layout.addLayout(status_row)

    def set_compact(self, compact: bool) -> None:
        self.setFixedHeight(106 if compact else 110)
        card_height = 48 if compact else 52
        for card in self.items.values():
            card.setFixedHeight(card_height)

    def update_view(self, model: MissionControlViewModel) -> None:
        self.items["stage"].update_item(StatusItem("当前阶段", model.stage, tone="primary"))
        self.items["uptime"].update_item(StatusItem("运行时长", model.uptime))
        self.items["mood"].update_item(StatusItem("市场情绪", model.market_mood, tone="positive" if "多" in model.market_mood else "warning"))
        self.items["personality"].update_item(StatusItem("当前人格", model.personality, tone="primary"))
        self.items["risk"].update_item(StatusItem("风险等级", model.risk_level, tone=model.risk_tone))
        self.items["online"].update_item(StatusItem("在线状态", _visible_short(model.online_status, 24), model.online_status, tone=model.online_tone))
        _set_source_badge(self.source_badge, self.source_internal, model.source_text, model.source_label, model.source_tone)
        self.source_badge.setToolTip(f"{model.source_text}\n{model.source_note}")
        self.time.setText(model.current_time)
        self.date.setText(model.current_date)


class VitalsGrid(GlassPanel):
    def __init__(self) -> None:
        super().__init__("生命体征", "档案读数", accent=True)
        source_row = QHBoxLayout()
        source_row.setSpacing(7)
        self.source_badge = _badge("Python快照", "snapshot", "SourceBadge")
        self.source_badge.setToolTip(source_badge_text("REAL_PYTHON_SNAPSHOT"))
        self.source_internal = _hidden_text("REAL_PYTHON_SNAPSHOT")
        self.mode_badge = _badge("基础读数 / 只读", "audit", "ModeBadge")
        source_row.addWidget(self.source_badge)
        source_row.addWidget(self.source_internal)
        source_row.addWidget(self.mode_badge)
        source_row.addStretch(1)
        self.layout.addLayout(source_row)
        self.grid = QGridLayout()
        self.grid.setSpacing(7)
        self.layout.addLayout(self.grid)

    def update_vitals(self, vitals: list[VitalItem]) -> None:
        _clear_layout(self.grid)
        for index, vital in enumerate(vitals):
            card = MetricCard(vital.label, vital.value, vital.delta, vital.progress)
            card.setMinimumHeight(56)
            _set_tone(card.value, vital.tone)
            row, col = divmod(index, 2)
            self.grid.addWidget(card, row, col)


class AIProfilePanel(GlassPanel):
    def __init__(self) -> None:
        super().__init__("AI交易员档案", "", accent=True)
        selector_row = QHBoxLayout()
        selector_row.setSpacing(7)
        selector_row.addWidget(_label("观察对象", "MetricLabel", False))
        self.agent_selector = QComboBox()
        self.agent_selector.setObjectName("AgentSelector")
        selector_row.addWidget(self.agent_selector, stretch=1)
        self.agent_type = _badge("主交易员", "primary", "ModeBadge")
        selector_row.addWidget(self.agent_type)
        self.layout.addLayout(selector_row)
        self.roster = QLabel("主交易员 | 守门员 | 动量 | 套利 | 逆向 | 风险 | 仲裁")
        self.roster.setObjectName("SmallText")
        self.roster.setWordWrap(True)
        self.layout.addWidget(self.roster)
        source_row = QHBoxLayout()
        source_row.setSpacing(7)
        self.source_badge = _badge("Python快照", "snapshot", "SourceBadge")
        self.source_badge.setToolTip(source_badge_text("REAL_PYTHON_SNAPSHOT"))
        self.source_internal = _hidden_text("REAL_PYTHON_SNAPSHOT")
        self.mode_badge = _badge("档案快照 / 只读", "audit", "ModeBadge")
        self.base_source_badge = _badge("Python快照", "snapshot", "MiniBadge")
        source_row.addWidget(self.source_badge)
        source_row.addWidget(self.source_internal)
        source_row.addWidget(self.mode_badge)
        source_row.addWidget(self.base_source_badge)
        source_row.addStretch(1)
        self.layout.addLayout(source_row)
        top = QHBoxLayout()
        top.setSpacing(10)
        self.avatar = AvatarWidget()
        top.addWidget(self.avatar, stretch=0)
        identity = QGridLayout()
        identity.setHorizontalSpacing(10)
        identity.setVerticalSpacing(4)
        self.codename = QLabel("--")
        self.codename.setObjectName("MetricValue")
        self.codename.setWordWrap(True)
        self.role = QLabel("--")
        self.role.setObjectName("MetricValue")
        self.role.setWordWrap(True)
        self.uptime = QLabel("--")
        self.uptime.setObjectName("MutedText")
        self.state = QLabel("--")
        self.state.setObjectName("Badge")
        _set_tone(self.state, "primary")
        self.stage = QLabel("--")
        self.stage.setObjectName("Badge")
        _set_tone(self.stage, "positive")
        self.duty = QLabel("--")
        self.duty.setObjectName("SmallText")
        self.duty.setWordWrap(True)
        self.readonly = QLabel("只读观察 / 不提供执行入口")
        self.readonly.setObjectName("SmallText")
        self.readonly.setWordWrap(True)
        identity.addWidget(_label("代号", "MetricLabel", False), 0, 0)
        identity.addWidget(self.codename, 0, 1)
        identity.addWidget(_label("角色", "MetricLabel", False), 1, 0)
        identity.addWidget(self.role, 1, 1)
        identity.addWidget(_label("在线", "MetricLabel", False), 2, 0)
        identity.addWidget(self.uptime, 2, 1)
        identity.addWidget(_label("状态", "MetricLabel", False), 3, 0)
        state_row = QHBoxLayout()
        state_row.setSpacing(6)
        state_row.addWidget(self.state)
        state_row.addWidget(self.stage)
        state_row.addStretch(1)
        identity.addLayout(state_row, 3, 1)
        identity.addWidget(_label("职责", "MetricLabel", False), 4, 0)
        identity.addWidget(self.duty, 4, 1)
        identity.addWidget(self.readonly, 5, 1)
        top.addLayout(identity, stretch=3)
        self.layout.addLayout(top)

    def update_view(self, model: MissionControlViewModel) -> None:
        if self.agent_selector.count() != len(model.available_agents):
            self.agent_selector.blockSignals(True)
            self.agent_selector.clear()
            for profile in model.available_agents:
                self.agent_selector.addItem(f"{profile.display_name} · {profile.agent_id}", profile.agent_id)
            self.agent_selector.blockSignals(False)
        index = self.agent_selector.findData(model.selected_agent_id)
        if index >= 0 and index != self.agent_selector.currentIndex():
            self.agent_selector.blockSignals(True)
            self.agent_selector.setCurrentIndex(index)
            self.agent_selector.blockSignals(False)
        self.codename.setText(model.codename)
        self.role.setText(model.role)
        self.uptime.setText(model.agent_age)
        self.state.setText(model.selected_agent.current_state)
        self.stage.setText(model.growth_stage)
        self.duty.setText(model.selected_agent.primary_duty)
        self.agent_type.setText(model.selected_agent_type)
        _set_tone(self.agent_type, "warning" if "风险" in model.selected_agent_type else "primary")
        self.source_badge.setText(source_display_short(model.selected_agent.source_text))
        self.source_badge.setToolTip(f"{model.selected_agent.source_text}\n{model.selected_agent.source_label}")
        _set_tone(self.source_badge, model.selected_agent.source_tone)


class PositionOverview(GlassPanel):
    def __init__(self) -> None:
        super().__init__("当前持仓", "只读观察", accent=True)
        self.host = QVBoxLayout()
        self.host.setSpacing(7)
        self.layout.addLayout(self.host)

    def update_positions(self, positions: list[PositionView]) -> None:
        _clear_layout(self.host)
        visible = [position for position in positions if position.active] or positions[:1]
        for position in visible[:1]:
            self.host.addWidget(self._card(position))

    def _card(self, position: PositionView) -> QWidget:
        card = QFrame()
        card.setObjectName("PositionCard")
        card.setProperty("active", "true" if position.active else "false")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(10, 8, 10, 8)
        layout.setSpacing(6)
        header = QHBoxLayout()
        title = QLabel(position.symbol)
        title.setObjectName("MetricValue")
        badge = QLabel(position.state_label)
        badge.setObjectName("Badge")
        _set_tone(badge, "positive" if position.active else "primary")
        header.addWidget(title)
        header.addStretch(1)
        header.addWidget(badge)
        layout.addLayout(header)
        grid = QGridLayout()
        grid.setSpacing(5)
        fields = [
            ("标记价", position.current_price),
            ("OKX日涨跌", position.day_change),
            ("更新时间", position.updated_at),
            ("状态", position.freshness),
        ]
        if position.active:
            fields.extend(
                [
                    ("开仓均价", position.average_price),
                    ("持仓金额", position.position_value),
                    ("浮动盈亏", position.pnl),
                    ("预估强平价", position.liquidation_price),
                    ("止损", position.stop_loss),
                    ("止盈", position.take_profit),
                    ("风险", position.risk_score),
                    ("来源", position.data_source),
                ]
            )
        else:
            fields.extend([("持仓", "无持仓"), ("来源", position.data_source)])
        for index, (label, value) in enumerate(fields):
            grid.addWidget(self._field(label, value, position.tone if label in {"OKX日涨跌", "浮动盈亏"} else "neutral"), index // 3, index % 3)
        layout.addLayout(grid)
        advice = QLabel(position.plain_advice)
        advice.setObjectName("MutedText")
        advice.setWordWrap(True)
        layout.addWidget(advice)
        return card

    def _field(self, label: str, value: str, tone: str) -> QWidget:
        box = QFrame()
        box.setObjectName("ChipFrame")
        layout = QVBoxLayout(box)
        layout.setContentsMargins(7, 5, 7, 5)
        layout.setSpacing(1)
        name = QLabel(label)
        name.setObjectName("MetricLabel")
        data = QLabel(value or "--")
        data.setObjectName("MetricValue")
        data.setWordWrap(True)
        _set_tone(data, tone)
        layout.addWidget(name)
        layout.addWidget(data)
        return box


class WatchlistPanel(GlassPanel):
    def __init__(self) -> None:
        super().__init__("观察标的", "", accent=True)
        source_row = QHBoxLayout()
        source_row.setSpacing(7)
        self.source_badge = _badge("Python快照", "snapshot", "SourceBadge")
        self.source_badge.setToolTip(source_badge_text("REAL_PYTHON_SNAPSHOT"))
        self.source_internal = _hidden_text("REAL_PYTHON_SNAPSHOT")
        self.chart_note = _badge("小图：只读快照", "audit", "ModeBadge")
        source_row.addWidget(self.source_badge)
        source_row.addWidget(self.source_internal)
        source_row.addWidget(self.chart_note)
        source_row.addStretch(1)
        self.layout.addLayout(source_row)
        self.host = QVBoxLayout()
        self.host.setSpacing(6)
        self.layout.addLayout(self.host)

    def update_watchlist(self, items: list[WatchSymbol]) -> None:
        _clear_layout(self.host)
        fallback_chart = any(item.price in {"", "--"} for item in items)
        self.chart_note.setText("小图：回退图形 / 非实时行情" if fallback_chart else "小图：只读快照")
        _set_tone(self.chart_note, "fallback" if fallback_chart else "audit")
        for item in items[:3]:
            card = QFrame()
            card.setObjectName("WatchCard")
            layout = QHBoxLayout(card)
            layout.setContentsMargins(9, 6, 9, 6)
            layout.setSpacing(8)
            symbol = QLabel(item.symbol)
            symbol.setObjectName("MetricValue")
            price = QLabel(item.price)
            price.setObjectName("MetricValue")
            change = QLabel(item.day_change)
            change.setObjectName("MetricValue")
            _set_tone(change, item.tone)
            sparkline = SparklineWidget(item.sparkline, item.tone)
            layout.addWidget(symbol)
            layout.addWidget(price)
            layout.addWidget(change)
            layout.addWidget(sparkline, stretch=1)
            self.host.addWidget(card)


class NowPlayingEpisodePanel(GlassPanel):
    def __init__(self) -> None:
        super().__init__("当前播放", "剧集回放", accent=True)
        self.card = QFrame()
        self.card.setObjectName("SceneCard")
        self.card.setProperty("active", "true")
        layout = QVBoxLayout(self.card)
        layout.setContentsMargins(10, 8, 10, 8)
        layout.setSpacing(5)
        head = QHBoxLayout()
        self.badge = QLabel("--")
        self.badge.setObjectName("Badge")
        self.source_badge = _badge("Python快照 · REAL_PYTHON_SNAPSHOT", "snapshot", "MiniBadge")
        self.source_internal = _hidden_text("REAL_PYTHON_SNAPSHOT")
        self.time = QLabel("--")
        self.time.setObjectName("MetricLabel")
        head.addWidget(self.badge)
        head.addWidget(self.source_badge)
        head.addWidget(self.source_internal)
        head.addStretch(1)
        head.addWidget(self.time)
        self.title = QLabel("--")
        self.title.setObjectName("MetricValue")
        self.body = QLabel("--")
        self.body.setObjectName("MutedText")
        self.body.setWordWrap(True)
        layout.addLayout(head)
        layout.addWidget(self.title)
        layout.addWidget(self.body)
        self.layout.addWidget(self.card)

    def update_episode(self, episodes: list[EpisodeView]) -> None:
        episode = next((item for item in episodes if item.active), episodes[0] if episodes else None)
        if episode is None:
            self.badge.setText("等待")
            self.time.setText("--:--")
            self.title.setText("等待新剧集")
            self.body.setText("当前没有新的决策片段。")
            _set_tone(self.badge, "primary")
            return
        self.badge.setText(episode.badge)
        _set_source_badge(self.source_badge, self.source_internal, episode.source_text, episode.source_label, "audit" if episode.audit_marker else view_source_tone(episode.source_label))
        self.time.setText(episode.time)
        self.title.setText(episode.title)
        self.body.setText(_visible_short(episode.body, 72))
        self.body.setToolTip(episode.body)
        _set_tone(self.badge, episode.tone)


class AISelfNarrativePanel(GlassPanel):
    def __init__(self) -> None:
        super().__init__("AI自述 / 实时旁白", "", accent=True)
        source_row = QHBoxLayout()
        source_row.setSpacing(7)
        self.source_badge = _badge("Python快照 · REAL_PYTHON_SNAPSHOT", "snapshot", "SourceBadge")
        self.source_internal = _hidden_text("REAL_PYTHON_SNAPSHOT")
        self.stale_note = _badge("旁白正常", "primary", "ModeBadge")
        source_row.addWidget(self.source_badge)
        source_row.addWidget(self.source_internal)
        source_row.addWidget(self.stale_note)
        source_row.addStretch(1)
        self.layout.addLayout(source_row)
        quote = QFrame()
        quote.setObjectName("NarrativeQuote")
        layout = QGridLayout(quote)
        layout.setContentsMargins(12, 9, 12, 9)
        layout.setHorizontalSpacing(12)
        layout.setVerticalSpacing(5)
        self.understanding = MetricCard("当前理解", "--")
        self.hesitation = MetricCard("当前犹豫", "--")
        self.current_action = MetricCard("当前行动", "--")
        self.next_action = MetricCard("下一步确认条件", "--")
        for card in [self.understanding, self.hesitation, self.current_action, self.next_action]:
            card.setMinimumHeight(66)
        layout.addWidget(self.understanding, 0, 0)
        layout.addWidget(self.hesitation, 0, 1)
        layout.addWidget(self.current_action, 1, 0)
        layout.addWidget(self.next_action, 1, 1)
        self.layout.addWidget(quote)
        summary = QHBoxLayout()
        summary.setSpacing(7)
        self.goal = MetricCard("当前目标", "--")
        self.action = MetricCard("审计动作", "--")
        self.confidence = MetricCard("AI信心", "--")
        for card in [self.goal, self.action, self.confidence]:
            card.setMinimumHeight(58)
        self.recap = QLabel("--")
        self.recap.setObjectName("MutedText")
        self.recap.setWordWrap(True)
        summary.addWidget(self.goal, stretch=2)
        summary.addWidget(self.action, stretch=1)
        summary.addWidget(self.confidence, stretch=1)
        summary.addWidget(self.recap, stretch=2)
        self.layout.addLayout(summary)

    def update_narrative(self, narrative: NarrativeView) -> None:
        _set_source_badge(self.source_badge, self.source_internal, narrative.source_text, narrative.source_label, narrative.source_tone)
        self.stale_note.setText(narrative.stale_note or "只读旁白")
        _set_tone(self.stale_note, "warning" if narrative.stale_note else "audit")
        quote = _short(narrative.quote, 118)
        recap = _short(narrative.recap, 100)
        self.understanding.update_item(StatusItem("当前理解", quote, narrative.source_text, tone="primary"))
        self.hesitation.update_item(StatusItem("当前犹豫", recap, "内部人格分歧只读展示", tone="warning"))
        self.current_action.update_item(StatusItem("当前行动", narrative.action, "不会触发真实下单", tone="warning" if "AUDIT" in narrative.action else "primary"))
        self.goal.update_item(StatusItem("当前目标", _short(narrative.current_goal, 34), tone="primary"))
        self.next_action.update_item(StatusItem("下一步确认条件", _short(narrative.next_action, 78), "满足条件后也只是提交候选审计", tone="primary"))
        self.action.update_item(StatusItem("审计动作", narrative.action, tone="warning" if "WAIT" in narrative.action or "AUDIT" in narrative.action else "primary"))
        self.confidence.update_item(StatusItem("AI信心", narrative.confidence, tone="warning"))
        self.recap.setText(f"记忆摘要：{_visible_short(narrative.recap, 70)}")
        self.recap.setToolTip(narrative.recap)


class DecisionTimeline(GlassPanel):
    def __init__(self) -> None:
        super().__init__("认知状态转移", "今日关键节点", accent=True)
        self.host = QHBoxLayout()
        self.host.setSpacing(7)
        self.layout.addLayout(self.host)

    def update_steps(self, steps: list[TimelineStep]) -> None:
        _clear_layout(self.host)
        visible_steps = steps[:3]
        for step in visible_steps:
            card = QFrame()
            card.setObjectName("TimelineCard")
            card.setProperty("active", "true" if step.active else "false")
            card.setMinimumWidth(220)
            layout = QVBoxLayout(card)
            layout.setContentsMargins(8, 6, 8, 6)
            layout.setSpacing(2)
            time = QLabel(step.time)
            time.setObjectName("MetricLabel")
            source = _badge(source_display_short(step.source_text), view_source_tone(step.source_label), "MiniBadge")
            source.setToolTip(step.source_text)
            internal = _hidden_text(step.source_label)
            _set_tone(source, "audit" if step.audit_marker else view_source_tone(step.source_label))
            title = QLabel(step.title)
            title.setObjectName("MetricValue")
            detail = QLabel(step.detail)
            detail.setObjectName("SmallText")
            detail.setWordWrap(True)
            detail.setToolTip(step.detail)
            layout.addWidget(time)
            layout.addWidget(source)
            layout.addWidget(internal)
            layout.addWidget(title)
            if step.audit_marker:
                layout.addWidget(_badge(step.audit_marker, "audit", "MiniBadge"))
            detail.setText(_visible_short(step.detail, 38))
            layout.addWidget(detail)
            self.host.addWidget(card)
        self.host.addStretch(1)


class MarketPerceptionMap(GlassPanel):
    def __init__(self) -> None:
        super().__init__("市场感知 / 认知地图", "", accent=True)
        body = QHBoxLayout()
        body.setSpacing(10)
        left = QVBoxLayout()
        head = QHBoxLayout()
        self.symbol = QLabel("--")
        self.symbol.setObjectName("MetricValue")
        self.price = QLabel("--")
        self.price.setObjectName("MetricValue")
        self.change = QLabel("--")
        self.change.setObjectName("MetricValue")
        head.addWidget(self.symbol)
        head.addWidget(self.price)
        head.addWidget(self.change)
        head.addStretch(1)
        self.source_badge = _badge("Python快照 · REAL_PYTHON_SNAPSHOT", "snapshot", "SourceBadge")
        self.source_internal = _hidden_text("REAL_PYTHON_SNAPSHOT")
        self.chart_note = _badge("Python快照", "snapshot", "ModeBadge")
        head.addWidget(self.source_badge)
        head.addWidget(self.source_internal)
        head.addWidget(self.chart_note)
        left.addLayout(head)
        self.chart = MarketChart()
        left.addWidget(self.chart)
        body.addLayout(left, stretch=5)
        right = QVBoxLayout()
        summary_panel = QFrame()
        summary_panel.setObjectName("NarrativeQuote")
        summary_layout = QVBoxLayout(summary_panel)
        summary_layout.setContentsMargins(10, 8, 10, 8)
        title = QLabel("AI认知摘要")
        title.setObjectName("MetricValue")
        self.summary = QLabel("--")
        self.summary.setObjectName("MutedText")
        self.summary.setWordWrap(True)
        summary_layout.addWidget(title)
        summary_layout.addWidget(self.summary)
        right.addWidget(summary_panel)
        self.metric_grid = QGridLayout()
        self.metric_grid.setSpacing(7)
        right.addLayout(self.metric_grid)
        body.addLayout(right, stretch=3)
        self.layout.addLayout(body)

    def update_market(self, market: MarketView) -> None:
        self.symbol.setText(market.primary_symbol)
        self.price.setText(market.price)
        self.change.setText(market.change)
        _set_tone(self.change, market.change_tone)
        _set_source_badge(self.source_badge, self.source_internal, market.source_text, market.source_label, market.source_tone)
        self.chart_note.setText(market.chart_note)
        _set_tone(self.chart_note, "fallback" if market.chart_is_fallback else market.source_tone)
        self.chart.update_market(market)
        self.summary.setText("\n".join(f"• {item}" for item in market.summary))
        _clear_layout(self.metric_grid)
        for index, item in enumerate(market.metrics):
            card = MetricCard(item.label, item.value, item.caption)
            _set_tone(card.value, item.tone)
            self.metric_grid.addWidget(card, index // 2, index % 2)


class RiskMonitorPanel(GlassPanel):
    def __init__(self) -> None:
        super().__init__("风险哨兵", "全局健康", accent=True)
        head = QHBoxLayout()
        head.setSpacing(7)
        self.source_badge = _badge("Python快照 · REAL_PYTHON_SNAPSHOT", "snapshot", "SourceBadge")
        self.source_internal = _hidden_text("REAL_PYTHON_SNAPSHOT")
        self.audit_badge = _badge("执行候选仅审计", "audit", "ModeBadge")
        head.addWidget(self.source_badge)
        head.addWidget(self.source_internal)
        head.addWidget(self.audit_badge)
        head.addStretch(1)
        self.layout.addLayout(head)
        self.grid = QGridLayout()
        self.grid.setSpacing(7)
        self.layout.addLayout(self.grid)
        self.exposure = MetricCard("风险暴露", "--", "", 0)
        self.note = QLabel("--")
        self.note.setObjectName("MutedText")
        self.note.setWordWrap(True)
        self.layout.addWidget(self.exposure)
        self.layout.addWidget(self.note)

    def update_risk(self, risk: RiskView) -> None:
        _set_source_badge(self.source_badge, self.source_internal, risk.source_text, risk.source_label, risk.source_tone)
        _clear_layout(self.grid)
        for index, item in enumerate(risk.metrics):
            card = MetricCard(item.label, item.value, item.caption)
            _set_tone(card.value, item.tone)
            self.grid.addWidget(card, index // 2, index % 2)
        self.exposure.update_item(StatusItem("风险暴露", risk.exposure_text, risk.health_text, risk.tone, risk.exposure_score))
        self.note.setText(_short(risk.sentinel_note or risk.health_text, 96))


class LearningAuditPanel(GlassPanel):
    def __init__(self) -> None:
        super().__init__("学习审计 / 今日成长", "仅观察", accent=True)
        head = QHBoxLayout()
        self.source_badge = _badge("Python快照 · REAL_PYTHON_SNAPSHOT", "snapshot", "SourceBadge")
        self.source_internal = _hidden_text("REAL_PYTHON_SNAPSHOT")
        self.display_badge = _badge("学习更新：仅观察", "audit", "ModeBadge")
        head.addWidget(self.source_badge)
        head.addWidget(self.source_internal)
        head.addWidget(self.display_badge)
        head.addStretch(1)
        self.layout.addLayout(head)
        self.grid = QGridLayout()
        self.grid.setSpacing(7)
        self.layout.addLayout(self.grid)

    def update_learning(self, learning: LearningView) -> None:
        _set_source_badge(self.source_badge, self.source_internal, learning.source_text, learning.source_label, learning.source_tone)
        self.display_badge.setText(learning.display_note)
        _set_tone(self.display_badge, "audit")
        _clear_layout(self.grid)
        sections = [
            ("最近发现", learning.patterns),
            ("盈利特征", learning.wins),
            ("行为特征", learning.behavior),
            ("优化建议", learning.suggestions),
            ("版本历史", learning.versions),
        ]
        for index, (title, items) in enumerate(sections):
            card = MetricCard(title, "\n".join(f"• {_short(item, 30)}" for item in items[:2]))
            self.grid.addWidget(card, index // 3, index % 3)


class BehaviorQualityPanel(GlassPanel):
    def __init__(self) -> None:
        super().__init__("人格特征 / 行为质量", "辅助观察", accent=True)
        self.gauge_row = QHBoxLayout()
        self.gauge_row.setSpacing(7)
        self.layout.addLayout(self.gauge_row)
        self.detail = QLabel("--")
        self.detail.setObjectName("MutedText")
        self.detail.setWordWrap(True)
        self.layout.addWidget(self.detail)

    def update_behavior(self, behavior: BehaviorView) -> None:
        _clear_layout(self.gauge_row)
        for gauge in behavior.gauges:
            card = MetricCard(gauge.label, gauge.value, "", gauge.progress)
            card.setMaximumWidth(96)
            _set_tone(card.value, gauge.tone)
            self.gauge_row.addWidget(card)
        self.detail.setText(
            f"核心特质：{' / '.join(behavior.traits)}    "
            f"当前风格：{behavior.style}    决策偏好：{behavior.decision_bias}    交易频率：{behavior.trading_frequency}"
        )


class ExceptionMonitorPanel(GlassPanel):
    def __init__(self) -> None:
        super().__init__("异常监控", "自动恢复", accent=True)
        self.note = QLabel("无异常时保持低强度；重连、过期、降级会在此处提示。")
        self.note.setObjectName("SmallText")
        self.note.setWordWrap(True)
        self.layout.addWidget(self.note)
        self.grid = QGridLayout()
        self.grid.setSpacing(7)
        self.layout.addLayout(self.grid)

    def update_exceptions(self, exceptions: ExceptionView) -> None:
        _clear_layout(self.grid)
        for index, item in enumerate(exceptions.metrics):
            card = MetricCard(item.label, item.value, item.caption)
            _set_tone(card.value, item.tone)
            self.grid.addWidget(card, index // 3, index % 3)


class CounterfactualPanel(GlassPanel):
    def __init__(self) -> None:
        super().__init__("反事实复盘", "为什么等待", accent=True)
        head = QHBoxLayout()
        self.source_badge = _badge("Python快照 · REAL_PYTHON_SNAPSHOT", "snapshot", "SourceBadge")
        self.source_internal = _hidden_text("REAL_PYTHON_SNAPSHOT")
        self.audit_badge = _badge("仅审计", "audit", "ModeBadge")
        head.addWidget(self.source_badge)
        head.addWidget(self.source_internal)
        head.addWidget(self.audit_badge)
        head.addStretch(1)
        self.layout.addLayout(head)
        self.actual = MetricCard("实际选择", "--")
        self.trade = MetricCard("如果交易", "--")
        self.wait = MetricCard("如果继续等待", "--")
        self.regret = MetricCard("后悔分数", "--")
        self.layout.addWidget(self.actual)
        compare = QHBoxLayout()
        compare.setSpacing(7)
        compare.addWidget(self.trade)
        compare.addWidget(self.wait)
        self.layout.addLayout(compare)
        self.layout.addWidget(self.regret)

    def update_counterfactual(self, counterfactual: CounterfactualView) -> None:
        _set_source_badge(self.source_badge, self.source_internal, counterfactual.source_text, counterfactual.source_label, counterfactual.source_tone)
        self.source_badge.setToolTip(counterfactual.source)
        self.audit_badge.setText(counterfactual.audit_marker or "仅审计")
        _set_tone(self.audit_badge, "audit")
        self.actual.update_item(StatusItem("实际选择", counterfactual.actual_action, "反事实只读复盘", tone="primary"))
        self.trade.update_item(StatusItem("如果交易", _short(counterfactual.if_trade, 58), "未发生真实交易", tone="warning"))
        self.wait.update_item(StatusItem("如果继续等待", _short(counterfactual.if_wait, 58), "等待路径评估", tone="primary"))
        self.regret.update_item(StatusItem("后悔分数", counterfactual.regret_score, counterfactual.conclusion, "warning"))


class MultiAgentCouncilSummary(GlassPanel):
    def __init__(self) -> None:
        super().__init__("AI内部委员会", "V4.2 只读观察", accent=True)
        head = QHBoxLayout()
        self.source_badge = _badge("缺失 · MISSING", "missing", "SourceBadge")
        self.source_internal = _hidden_text("MISSING")
        self.audit_badge = _badge("影子模式 / 仅审计", "audit", "ModeBadge")
        head.addWidget(self.source_badge)
        head.addWidget(self.source_internal)
        head.addWidget(self.audit_badge)
        head.addStretch(1)
        self.layout.addLayout(head)
        self.status = MetricCard("首席仲裁", "--")
        self.conflict = MetricCard("内部冲突", "--", "", 0)
        self.consensus = MetricCard("共识分", "--")
        self.winners = MetricCard("支持人格", "--")
        self.dissenters = MetricCard("反对人格", "--")
        self.summary = QLabel("--")
        self.summary.setObjectName("MutedText")
        self.summary.setWordWrap(True)
        self.risk = QLabel("--")
        self.risk.setObjectName("MutedText")
        self.risk.setWordWrap(True)
        self.dry_run = QLabel("--")
        self.dry_run.setObjectName("MutedText")
        self.dry_run.setWordWrap(True)
        top = QHBoxLayout()
        top.setSpacing(7)
        top.addWidget(self.status, stretch=2)
        top.addWidget(self.conflict, stretch=1)
        top.addWidget(self.consensus, stretch=1)
        self.layout.addLayout(top)
        agents = QHBoxLayout()
        agents.setSpacing(7)
        agents.addWidget(self.winners)
        agents.addWidget(self.dissenters)
        self.layout.addLayout(agents)
        self.layout.addWidget(self.summary)
        self.layout.addWidget(self.risk)
        self.layout.addWidget(self.dry_run)

    def update_council(self, council: CouncilView) -> None:
        _set_source_badge(self.source_badge, self.source_internal, council.source_text, council.source_label, council.source_tone)
        self.audit_badge.setText(council.audit_marker)
        _set_tone(self.audit_badge, "audit")
        self.status.update_item(StatusItem("首席仲裁", council.final_action or council.status, council.status, tone="positive" if council.active else "warning"))
        conflict_percent = _percent_int(council.conflict)
        self.conflict.update_item(StatusItem("内部冲突", _conflict_level(conflict_percent), council.conflict, "warning" if conflict_percent >= 45 else "primary", conflict_percent))
        self.consensus.update_item(StatusItem("共识分", council.consensus, "委员会投票", "primary"))
        self.winners.update_item(StatusItem("支持人格", _short(council.winning_agents, 42), "winning agents", "positive"))
        self.dissenters.update_item(StatusItem("反对人格", _short(council.dissenting_agents, 42), "dissenting agents", "warning"))
        self.summary.setText(_short(council.summary, 92))
        self.risk.setText(_short(council.risk_note, 72))
        self.dry_run.setText(_short(council.dry_run_note, 80))


class EpisodeTimeline(GlassPanel):
    def __init__(self) -> None:
        super().__init__("剧集回放 / 决策纪录片", "时间线回放", accent=True)
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.host = QWidget()
        self.row = QHBoxLayout(self.host)
        self.row.setContentsMargins(0, 0, 0, 0)
        self.row.setSpacing(8)
        self.scroll.setWidget(self.host)
        self.layout.addWidget(self.scroll)

    def update_episodes(self, episodes: list[EpisodeView]) -> None:
        _clear_layout(self.row)
        for episode in episodes:
            self.row.addWidget(SceneCard(episode))
        self.row.addStretch(1)


class SceneCard(QFrame):
    def __init__(self, episode: EpisodeView) -> None:
        super().__init__()
        self.setObjectName("SceneCard")
        self.setProperty("active", "true" if episode.active else "false")
        self.setMinimumWidth(330)
        self.setMaximumWidth(380)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 6, 8, 6)
        layout.setSpacing(4)
        top = QHBoxLayout()
        badge = QLabel(episode.badge)
        badge.setObjectName("Badge")
        _set_tone(badge, episode.tone)
        source = _badge(source_display_short(episode.source_text), view_source_tone(episode.source_label), "MiniBadge")
        source.setToolTip(episode.source_text)
        internal = _hidden_text(episode.source_label)
        _set_tone(source, "audit" if episode.audit_marker else view_source_tone(episode.source_label))
        time = QLabel(episode.time)
        time.setObjectName("MetricLabel")
        top.addWidget(badge)
        top.addWidget(source)
        top.addWidget(internal)
        top.addStretch(1)
        top.addWidget(time)
        title = QLabel(episode.title)
        title.setObjectName("MetricValue")
        body = QLabel(_visible_short(episode.body, 68))
        body.setObjectName("MutedText")
        body.setWordWrap(True)
        body.setToolTip(episode.body)
        body.setMaximumHeight(44)
        layout.addLayout(top)
        layout.addWidget(title)
        if episode.audit_marker:
            layout.addWidget(_badge(episode.audit_marker, "audit", "MiniBadge"))
        layout.addWidget(body)


class MissionControlPage(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self.setObjectName("MissionControlRoot")
        self.top_bar = TopStatusBar()
        self.profile = AIProfilePanel()
        self.vitals = VitalsGrid()
        self.positions = PositionOverview()
        self.watchlist = WatchlistPanel()
        self.now_playing = NowPlayingEpisodePanel()
        self.narrative = AISelfNarrativePanel()
        self.timeline = DecisionTimeline()
        self.market = MarketPerceptionMap()
        self.risk = RiskMonitorPanel()
        self.learning = LearningAuditPanel()
        self.behavior = BehaviorQualityPanel()
        self.exceptions = ExceptionMonitorPanel()
        self.counterfactual = CounterfactualPanel()
        self.council = MultiAgentCouncilSummary()
        self.episodes = EpisodeTimeline()
        self.current_model: MissionControlViewModel | None = None
        self._layout_ready = False
        self._build_layout()
        self.profile.agent_selector.currentIndexChanged.connect(self._agent_selection_changed)
        self._layout_ready = True
        self._apply_responsive_layout()

    def _agent_selection_changed(self, _index: int) -> None:
        agent_id = self.profile.agent_selector.currentData()
        if self.current_model is None or not agent_id:
            return
        self.update_view(self.current_model.with_selected_agent(str(agent_id)))

    def select_agent(self, agent_id: str) -> None:
        if self.current_model is None:
            return
        index = self.profile.agent_selector.findData(agent_id)
        if index >= 0:
            self.profile.agent_selector.blockSignals(True)
            self.profile.agent_selector.setCurrentIndex(index)
            self.profile.agent_selector.blockSignals(False)
        self.update_view(self.current_model.with_selected_agent(agent_id))

    def _build_layout(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(10, 6, 10, 6)
        root.setSpacing(7)
        root.addWidget(self.top_bar)
        main = QHBoxLayout()
        main.setSpacing(9)

        self.left_host = QWidget()
        self.left_host.setFixedWidth(382)
        left = QVBoxLayout(self.left_host)
        left.setContentsMargins(0, 0, 0, 0)
        left.setSpacing(8)
        left.addWidget(self.profile)
        left.addWidget(self.vitals)
        left.addWidget(self.positions)
        left.addWidget(self.watchlist)
        left.addWidget(self.now_playing)
        left.addStretch(1)
        self.left_scroll = QScrollArea()
        self.left_scroll.setWidgetResizable(True)
        self.left_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.left_scroll.setWidget(self.left_host)
        main.addWidget(self.left_scroll)

        self.center_host = QWidget()
        center = QVBoxLayout(self.center_host)
        center.setContentsMargins(0, 0, 0, 0)
        center.setSpacing(8)
        center.addWidget(self.narrative)
        center.addWidget(self.timeline)
        center.addWidget(self.market, stretch=1)
        center.addWidget(self.episodes)
        main.addWidget(self.center_host, stretch=1)

        self.right_host = QWidget()
        self.right_host.setFixedWidth(430)
        right = QVBoxLayout(self.right_host)
        right.setContentsMargins(0, 0, 0, 0)
        right.setSpacing(6)
        self.right_tabs = QTabWidget()
        self.right_tabs.setObjectName("RightMonitorTabs")
        self.right_tabs.addTab(self.risk, "风险")
        self.right_tabs.addTab(self.council, "委员会")
        self.right_tabs.addTab(self.counterfactual, "反事实")
        learning_tab = QWidget()
        learning_layout = QVBoxLayout(learning_tab)
        learning_layout.setContentsMargins(0, 0, 0, 0)
        learning_layout.setSpacing(6)
        learning_layout.addWidget(self.learning)
        learning_layout.addWidget(self.behavior)
        self.right_tabs.addTab(learning_tab, "成长")
        exception_tab = QWidget()
        exception_layout = QVBoxLayout(exception_tab)
        exception_layout.setContentsMargins(0, 0, 0, 0)
        exception_layout.addWidget(self.exceptions)
        self.right_tabs.addTab(exception_tab, "异常")
        right.addWidget(self.right_tabs)
        main.addWidget(self.right_host)
        root.addLayout(main, stretch=1)

    def resizeEvent(self, event) -> None:  # type: ignore[override]
        super().resizeEvent(event)
        if self._layout_ready:
            self._apply_responsive_layout()

    def _apply_responsive_layout(self) -> None:
        width = max(self.width(), 1180)
        height = max(self.height(), 680)
        compact = width < 1500 or height < 900
        self.top_bar.set_compact(compact)

        content_width = max(900, width - 38)
        if compact:
            left_width = max(370, min(400, int(content_width * 0.285)))
            right_width = max(320, min(360, int(content_width * 0.235)))
        else:
            left_width = max(390, min(430, int(content_width * 0.255)))
            right_width = max(400, min(440, int(content_width * 0.250)))
        self.left_host.setFixedWidth(left_width)
        self.left_scroll.setFixedWidth(left_width)
        self.right_host.setFixedWidth(right_width)

        main_height = max(560, height - self.top_bar.height() - 32)
        self.profile.setFixedHeight(285 if compact else 300)
        self.vitals.setFixedHeight(230 if compact else 220)
        self.positions.setFixedHeight(150 if compact else 165)
        self.watchlist.setFixedHeight(112 if compact else 120)
        self.now_playing.setFixedHeight(130 if compact else 140)

        self.narrative.setFixedHeight(max(240, min(292, int(main_height * 0.370))))
        self.timeline.setFixedHeight(max(152, min(182, int(main_height * 0.215))))
        self.episodes.setFixedHeight(max(172, min(205, int(main_height * 0.225))))
        self.market.chart.setMinimumHeight(95 if compact else 120)

        self.right_tabs.setMinimumHeight(max(520, main_height - 4))
        for panel in [self.risk, self.council, self.counterfactual, self.learning, self.behavior, self.exceptions]:
            panel.setMinimumHeight(180 if panel in {self.risk, self.council, self.counterfactual} else 140)

    def update_view(self, model: MissionControlViewModel) -> None:
        self.current_model = model
        self.top_bar.update_view(model)
        self.profile.agent_selector.blockSignals(True)
        self.profile.update_view(model)
        self.profile.agent_selector.blockSignals(False)
        self.vitals.update_vitals(model.vitals)
        self.positions.update_positions(model.positions)
        self.watchlist.update_watchlist(model.watchlist)
        self.now_playing.update_episode(model.episodes)
        self.narrative.update_narrative(model.narrative)
        self.timeline.update_steps(model.timeline)
        self.market.update_market(model.market)
        self.risk.update_risk(model.risk)
        self.learning.update_learning(model.learning)
        self.behavior.update_behavior(model.behavior)
        self.exceptions.update_exceptions(model.exceptions)
        self.counterfactual.update_counterfactual(model.counterfactual)
        self.council.update_council(model.council)
        self.episodes.update_episodes(model.episodes)
