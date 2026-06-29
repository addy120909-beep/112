from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QComboBox,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QProgressBar,
    QScrollArea,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from trading_system.mission_control.agent_directory import AgentProfile
from trading_system.mission_control.source_labels import (
    format_event_type_label,
    format_source_label,
    readable_value,
    source_tone,
    summarize_text,
)
from trading_system.mission_control.ui_components import (
    V3AiAvatar,
    V3CircularGauge,
    V3IconButton,
    V3MarketChart,
    V3MissionLogo,
    V3PlaybackWaveform,
    V3SceneThumbnail,
    V3Sparkline,
    apply_tone,
    clear_layout,
    create_agent_chip,
    create_hidden_label,
    create_metric_card,
    create_panel,
    create_scene_card,
    create_source_badge,
    create_status_chip,
    create_wrapped_label,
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
)


def _percent(value: str) -> int:
    text = str(value or "").replace("%", "").strip()
    try:
        number = float(text)
    except ValueError:
        return 0
    if number <= 1:
        number *= 100
    return max(0, min(100, int(round(number))))


def _tone_for_text(text: str, fallback: str = "primary") -> str:
    value = str(text or "")
    if any(item in value for item in ["高", "否决", "风险", "降级", "过期", "ERROR"]):
        return "warning"
    if any(item in value for item in ["低", "健康", "运行", "实时"]):
        return "positive"
    return fallback


def _first_display_line(value: object) -> str:
    lines = [line.strip() for line in str(value or "").splitlines() if line.strip()]
    return lines[0] if lines else "暂无实时数据"


def _compact_agent_text(value: object, fallback: str = "暂无人格数据") -> str:
    text = readable_value(value, fallback)
    replacements = {
        "TraderAgent": "主交易员",
        "ConservativeGuardian": "守门员",
        "MomentumScout": "动量",
        "ArbitrageSpecialist": "套利",
        "ContrarianAnalyst": "逆向",
        "RiskSentinel": "风险",
        "ChiefArbiter": "仲裁",
    }
    for raw, label in replacements.items():
        text = text.replace(raw, label)
    return summarize_text(text, fallback, 52)


class MiniMetric(QFrame):
    def __init__(self, title: str) -> None:
        super().__init__()
        self.setObjectName("V3MetricCard")
        self.setMinimumHeight(54)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(9, 7, 9, 7)
        layout.setSpacing(2)
        self.title = QLabel(title)
        self.title.setObjectName("MetricLabel")
        self.value = QLabel("--")
        self.value.setObjectName("V3CardTitle")
        self.value.setWordWrap(True)
        layout.addWidget(self.title)
        layout.addWidget(self.value)

    def set_value(self, value: object, limit: int = 64, tone: str = "primary") -> None:
        text = summarize_text(value, limit=limit)
        self.value.setText(text)
        self.value.setToolTip(str(value))
        apply_tone(self.value, tone)


class FixedMetricCard(QFrame):
    def __init__(self, title: str = "--", compact: bool = False) -> None:
        super().__init__()
        self.setObjectName("V3MetricCard")
        self.setMinimumHeight(52 if compact else 66)
        self.setMaximumHeight(62 if compact else 78)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 5, 8, 5)
        layout.setSpacing(2)
        self.title = QLabel(title)
        self.title.setObjectName("MetricLabel")
        self.value = QLabel("暂无数据")
        self.value.setObjectName("V3MetricValue")
        self.value.setWordWrap(False)
        self.subtitle = QLabel("")
        self.subtitle.setObjectName("SmallText")
        self.subtitle.setWordWrap(False)
        self.progress = QProgressBar()
        self.progress.setRange(0, 100)
        self.progress.setValue(0)
        layout.addWidget(self.title)
        layout.addWidget(self.value)
        layout.addWidget(self.subtitle)
        layout.addWidget(self.progress)

    def update_card(
        self,
        title: object,
        value: object,
        subtitle: object = "",
        tone: str = "primary",
        progress: int | None = None,
        value_limit: int = 28,
    ) -> None:
        self.title.setText(summarize_text(title, "指标", 18))
        self.value.setText(summarize_text(value, "暂无数据", value_limit))
        self.value.setToolTip(str(value))
        self.subtitle.setText(summarize_text(subtitle, "", 28))
        self.subtitle.setToolTip(str(subtitle))
        self.subtitle.setVisible(bool(subtitle))
        self.progress.setVisible(progress is not None)
        if progress is not None:
            self.progress.setValue(max(0, min(100, int(progress))))
        apply_tone(self.value, tone)


class CompactStat(QFrame):
    def __init__(self, title: str, value: object = "--", subtitle: object = "", tone: str = "primary") -> None:
        super().__init__()
        self.setObjectName("V3MetricCard")
        self.setMinimumHeight(64)
        self.setMaximumHeight(98)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 6, 8, 6)
        layout.setSpacing(1)
        self.title = QLabel(title)
        self.title.setObjectName("MetricLabel")
        self.value = QLabel("--")
        self.value.setObjectName("V3CardTitle")
        self.value.setWordWrap(True)
        self.subtitle = QLabel("")
        self.subtitle.setObjectName("SmallText")
        self.subtitle.setWordWrap(True)
        layout.addWidget(self.title)
        layout.addWidget(self.value)
        layout.addWidget(self.subtitle)
        self.update_stat(value, subtitle, tone)

    def update_stat(self, value: object, subtitle: object = "", tone: str = "primary") -> None:
        self.value.setText(summarize_text(value, "暂无数据", 52))
        self.value.setToolTip(str(value))
        self.subtitle.setText(summarize_text(subtitle, "", 48))
        self.subtitle.setToolTip(str(subtitle))
        self.subtitle.setVisible(bool(subtitle))
        apply_tone(self.value, tone)


class ReadableSummaryCard(QFrame):
    def __init__(self, title: str) -> None:
        super().__init__()
        self.setObjectName("V3MetricCard")
        self.setMinimumHeight(92)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 8, 10, 8)
        layout.setSpacing(4)
        self.title = QLabel(title)
        self.title.setObjectName("MetricLabel")
        self.value = QLabel("暂无实时数据")
        self.value.setObjectName("V3BodyText")
        self.value.setWordWrap(True)
        self.value.setMinimumHeight(44)
        self.subtitle = QLabel("")
        self.subtitle.setObjectName("SmallText")
        self.subtitle.setWordWrap(True)
        layout.addWidget(self.title)
        layout.addWidget(self.value)
        layout.addWidget(self.subtitle)

    def update_summary(self, value: object, subtitle: object = "", tone: str = "primary", limit: int = 96) -> None:
        text = summarize_text(value, "暂无实时数据", limit)
        self.value.setText(text)
        self.value.setToolTip(str(value))
        self.subtitle.setText(summarize_text(subtitle, "", 76))
        self.subtitle.setToolTip(str(subtitle))
        self.subtitle.setVisible(bool(subtitle))
        apply_tone(self.value, tone)


class NarrativeField(QFrame):
    def __init__(self, title: str) -> None:
        super().__init__()
        self.setObjectName("V3MetricCard")
        self.setMinimumHeight(38)
        self.setMaximumHeight(44)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(9, 6, 9, 6)
        layout.setSpacing(6)
        self.title = QLabel(title)
        self.title.setObjectName("MetricLabel")
        self.title.setMinimumWidth(58)
        self.value = QLabel("暂无实时数据")
        self.value.setObjectName("V3BodyText")
        self.value.setWordWrap(False)
        self.value.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)
        layout.addWidget(self.title)
        layout.addWidget(self.value, stretch=1)

    def update_text(self, value: object, tone: str = "primary", limit: int = 56) -> None:
        text = summarize_text(value, "暂无实时数据", limit)
        self.value.setText(text)
        self.value.setToolTip(str(value))
        apply_tone(self.value, tone)


class V3TopStatusBar(QFrame):
    def __init__(self) -> None:
        super().__init__()
        self.setObjectName("TopStatusBar")
        self.setFixedHeight(66)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(12, 6, 12, 6)
        layout.setSpacing(9)
        menu = V3IconButton("≡", "菜单", "primary")
        logo = V3MissionLogo()
        title = QLabel("Mission Control | AI交易员观察台")
        title.setObjectName("AppTitle")
        title.setMinimumWidth(250)
        layout.addWidget(menu)
        layout.addWidget(logo)
        layout.addWidget(title, stretch=3)

        self.cards: dict[str, QFrame] = {}
        for key, title_text in [
            ("stage", "当前阶段"),
            ("uptime", "运行时长"),
            ("mood", "市场情绪"),
            ("personality", "当前人格"),
            ("risk", "风险等级"),
            ("online", "在线状态"),
        ]:
            card = self._status_card(title_text)
            self.cards[key] = card
            layout.addWidget(card, stretch=0)

        self.source_badge = create_source_badge("REAL_PYTHON_SNAPSHOT")
        self.source_internal = create_hidden_label("REAL_PYTHON_SNAPSHOT")
        self.mode_badge = create_status_chip("只读观察 / Shadow / Audit-only", "audit")
        self.notify_badge = V3IconButton("!", "通知", "warning")
        self.settings_badge = V3IconButton("*", "设置", "primary")
        self.time = QLabel("--:--:--")
        self.time.setObjectName("HeroValue")
        self.date = QLabel("--")
        self.date.setObjectName("PanelSubtitle")
        clock = QVBoxLayout()
        clock.setSpacing(1)
        clock.addWidget(self.time, alignment=Qt.AlignmentFlag.AlignRight)
        clock.addWidget(self.date, alignment=Qt.AlignmentFlag.AlignRight)
        layout.addWidget(self.source_badge)
        layout.addWidget(self.source_internal)
        layout.addWidget(self.mode_badge)
        layout.addWidget(self.notify_badge)
        layout.addWidget(self.settings_badge)
        layout.addLayout(clock)

    def _status_card(self, title: str) -> QFrame:
        card = QFrame()
        card.setObjectName("V3MetricCard")
        card.setMinimumWidth(98)
        card.setMaximumWidth(122)
        card.setMaximumHeight(48)
        layout = QVBoxLayout(card)
        layout.setContentsMargins(8, 4, 8, 4)
        layout.setSpacing(1)
        label = QLabel(title)
        label.setObjectName("MetricLabel")
        value = QLabel("--")
        value.setObjectName("V3CardTitle")
        value.setWordWrap(True)
        card.title_label = label  # type: ignore[attr-defined]
        card.value_label = value  # type: ignore[attr-defined]
        layout.addWidget(label)
        layout.addWidget(value)
        return card

    def _set_card(self, key: str, value: object, tone: str = "primary") -> None:
        label = self.cards[key].value_label  # type: ignore[attr-defined]
        label.setText(summarize_text(value, limit=36))
        label.setToolTip(str(value))
        apply_tone(label, tone)

    def update_view(self, model: MissionControlViewModel) -> None:
        self._set_card("stage", model.stage, "primary")
        self._set_card("uptime", model.uptime, "primary")
        self._set_card("mood", model.market_mood, "positive" if "多" in model.market_mood else "warning")
        self._set_card("personality", model.personality, "primary")
        self._set_card("risk", model.risk_level, model.risk_tone)
        self._set_card("online", model.online_status, model.online_tone)
        self.source_badge.setText(format_source_label(model.source_label))
        self.source_badge.setToolTip(f"{model.source_text}\n{model.source_note}")
        self.source_internal.setText(model.source_label)
        apply_tone(self.source_badge, source_tone(model.source_label))
        self.time.setText(model.current_time)
        self.date.setText(model.current_date)


class AIProfilePanelV3(QFrame):
    def __init__(self) -> None:
        super().__init__()
        self.panel = create_panel("AI交易员档案")
        self.setMaximumHeight(248)
        self.panel.layout.setContentsMargins(11, 8, 11, 8)
        self.panel.layout.setSpacing(5)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.panel)
        self.agent_selector = QComboBox()
        self.agent_selector.setObjectName("AgentSelector")
        selector = QHBoxLayout()
        selector.setSpacing(8)
        selector.addWidget(QLabel("观察对象"))
        selector.addWidget(self.agent_selector, stretch=1)
        self.panel.layout.addLayout(selector)
        self.chips = QHBoxLayout()
        self.chips.setSpacing(5)
        self.panel.layout.addLayout(self.chips)
        self._chip_signature = ""
        body = QHBoxLayout()
        body.setSpacing(10)
        self.avatar = V3AiAvatar()
        body.addWidget(self.avatar)
        info = QVBoxLayout()
        info.setSpacing(4)
        self.codename = QLabel("--")
        self.codename.setObjectName("V3MetricValue")
        self.role = QLabel("--")
        self.role.setObjectName("V3CardTitle")
        self.role.setWordWrap(True)
        self.source_badge = create_source_badge("REAL_PYTHON_SNAPSHOT")
        self.source_internal = create_hidden_label("REAL_PYTHON_SNAPSHOT")
        self.base_source_badge = create_source_badge("REAL_PYTHON_SNAPSHOT")
        self.readonly = create_status_chip("只读观察", "audit")
        info.addWidget(self.codename)
        info.addWidget(self.role)
        self.meta_line = QLabel("在线等待 · 观察学习期")
        self.meta_line.setObjectName("MetricLabel")
        self.meta_line.setWordWrap(True)
        self.state_line = QLabel("状态：等待在线数据")
        self.state_line.setObjectName("MetricLabel")
        self.state_line.setWordWrap(True)
        badge_row = QHBoxLayout()
        badge_row.setSpacing(5)
        badge_row.addWidget(self.source_badge)
        badge_row.addWidget(self.base_source_badge)
        badge_row.addWidget(self.readonly)
        badge_row.addStretch(1)
        info.addWidget(self.meta_line)
        info.addWidget(self.state_line)
        info.addLayout(badge_row)
        info.addWidget(self.source_internal)
        body.addLayout(info, stretch=1)
        self.panel.layout.addLayout(body)
        self.duty = create_wrapped_label("暂无该智能体实时事件，当前显示回退说明。", max_lines=2)
        self.panel.layout.addWidget(self.duty)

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
        chip_signature = "|".join(f"{profile.agent_id}:{profile.agent_id == model.selected_agent_id}" for profile in model.available_agents)
        if chip_signature != self._chip_signature:
            self._chip_signature = chip_signature
            clear_layout(self.chips)
            for profile in model.available_agents:
                chip = create_agent_chip(profile, profile.agent_id == model.selected_agent_id)
                self.chips.addWidget(chip)
            self.chips.addStretch(1)
        self.codename.setText(model.selected_agent.agent_id)
        self.role.setText(model.selected_agent.role)
        self.meta_line.setText(
            summarize_text(f"在线 {readable_value(model.agent_age, '等待')} · {model.selected_agent.growth_stage}", limit=34)
        )
        self.state_line.setText(summarize_text(f"状态：{model.selected_agent.current_state}", limit=30))
        self.source_badge.setText(format_source_label(model.selected_agent.source_label))
        self.source_badge.setToolTip(model.selected_agent.source_text)
        self.source_internal.setText(model.selected_agent.source_label)
        apply_tone(self.source_badge, source_tone(model.selected_agent.source_label))
        self.duty.setText(summarize_text(model.selected_agent.primary_duty, limit=110))
        self.duty.setToolTip(model.selected_agent.primary_duty)


class VitalsGridV3(QFrame):
    def __init__(self) -> None:
        super().__init__()
        self.panel = create_panel("生命体征", subtitle="实时状态")
        self.setMaximumHeight(196)
        self.panel.layout.setContentsMargins(11, 8, 11, 8)
        self.panel.layout.setSpacing(6)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.panel)
        self.base_source_badge = create_source_badge("REAL_PYTHON_SNAPSHOT")
        self.panel.layout.addWidget(self.base_source_badge, alignment=Qt.AlignmentFlag.AlignLeft)
        self.grid = QGridLayout()
        self.grid.setSpacing(8)
        self.panel.layout.addLayout(self.grid)
        self.cards = [FixedMetricCard() for _ in range(4)]
        for index, card in enumerate(self.cards):
            self.grid.addWidget(card, index // 2, index % 2)

    def update_vitals(self, vitals: list[VitalItem]) -> None:
        for index, card in enumerate(self.cards):
            if index < len(vitals):
                item = vitals[index]
                card.update_card(item.label, readable_value(item.value), item.delta, item.tone, item.progress)
                card.show()
            else:
                card.update_card("暂无指标", "暂无数据", "", "primary", None)
                card.hide()


class PositionOverviewV3(QFrame):
    def __init__(self) -> None:
        super().__init__()
        self.panel = create_panel("当前持仓", subtitle="只读观察")
        self.setMaximumHeight(128)
        self.panel.layout.setContentsMargins(11, 8, 11, 8)
        self.panel.layout.setSpacing(6)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.panel)
        self.host = QVBoxLayout()
        self.host.setSpacing(8)
        self.panel.layout.addLayout(self.host)
        header = QHBoxLayout()
        self.symbol = QLabel("暂无持仓 · 观察中")
        self.symbol.setObjectName("V3CardTitle")
        header.addWidget(self.symbol)
        header.addStretch(1)
        self.host.addLayout(header)
        self.price_line = QLabel("标记价：暂无数据")
        self.price_line.setObjectName("V3BodyText")
        self.pnl_line = QLabel("浮动盈亏：暂无数据")
        self.pnl_line.setObjectName("V3BodyText")
        self.source_line = QLabel("来源：缺失")
        self.source_line.setObjectName("SmallText")
        for label in [self.price_line, self.pnl_line, self.source_line]:
            label.setWordWrap(False)
            self.host.addWidget(label)
        self.advice = create_wrapped_label("暂无持仓，AI 处于观察状态。", max_lines=1)
        self.host.addWidget(self.advice)

    def update_positions(self, positions: list[PositionView]) -> None:
        position = next((item for item in positions if item.active), positions[0] if positions else None)
        if position is None:
            self.symbol.setText("暂无持仓 · 观察中")
            self.price_line.setText("标记价：暂无数据")
            self.pnl_line.setText("浮动盈亏：暂无数据")
            self.source_line.setText("来源：缺失")
            self.advice.setText("暂无持仓，AI 处于观察状态。")
            return
        self.symbol.setText(summarize_text(f"{readable_value(position.symbol, 'BTC-USDT-SWAP')} · {position.state_label}", limit=34))
        self.symbol.setToolTip(position.symbol)
        self.price_line.setText(summarize_text(f"标记价：{readable_value(position.current_price)} · 方向：{readable_value(position.direction)}", limit=46))
        self.pnl_line.setText(summarize_text(f"浮动盈亏：{readable_value(position.pnl)}", limit=36))
        apply_tone(self.pnl_line, _tone_for_text(str(position.pnl)))
        self.source_line.setText(summarize_text(f"来源：{readable_value(position.data_source)}", limit=42))
        self.advice.setText(summarize_text(position.plain_advice or "暂无持仓，AI 正在观察 BTC/ETH。", limit=54))
        self.advice.setToolTip(position.plain_advice)


class WatchlistPanelV3(QFrame):
    def __init__(self) -> None:
        super().__init__()
        self.panel = create_panel("观察标的", "REAL_PYTHON_SNAPSHOT")
        self.setMaximumHeight(112)
        self.panel.layout.setContentsMargins(11, 8, 11, 8)
        self.panel.layout.setSpacing(6)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.panel)
        self.host = QVBoxLayout()
        self.host.setSpacing(8)
        self.panel.layout.addLayout(self.host)

    def update_watchlist(self, items: list[WatchSymbol]) -> None:
        clear_layout(self.host)
        for item in items[:3]:
            row = QFrame()
            row.setObjectName("V3MetricCard")
            layout = QHBoxLayout(row)
            layout.setContentsMargins(10, 7, 10, 7)
            symbol = QLabel(item.symbol)
            symbol.setObjectName("V3CardTitle")
            price = QLabel(readable_value(item.price, "等待行情"))
            price.setObjectName("V3CardTitle")
            change = QLabel(readable_value(item.day_change, "0.00%"))
            change.setObjectName("MetricValue")
            apply_tone(change, item.tone)
            spark = V3Sparkline(item.sparkline, item.tone)
            layout.addWidget(symbol)
            layout.addWidget(price)
            layout.addWidget(change)
            layout.addWidget(spark, stretch=1)
            self.host.addWidget(row)
        if not items:
            self.host.addWidget(create_wrapped_label("等待事件流，当前使用回退观察标的。", max_lines=2))


class CurrentPlaybackPanelV3(QFrame):
    def __init__(self) -> None:
        super().__init__()
        self.panel = create_panel("当前播放", subtitle="当前片段")
        self.setMaximumHeight(154)
        self.panel.layout.setContentsMargins(11, 8, 11, 8)
        self.panel.layout.setSpacing(6)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.panel)
        self.title = QLabel("--")
        self.title.setObjectName("V3CardTitle")
        self.body = create_wrapped_label("--", max_lines=2)
        self.source = create_source_badge("MISSING")
        self.source_internal = create_hidden_label("MISSING")
        self.thumbnail = V3SceneThumbnail()
        self.waveform = V3PlaybackWaveform()
        self.speed = create_status_chip("1.0x", "primary")
        row = QHBoxLayout()
        row.addWidget(self.source)
        row.addWidget(self.source_internal)
        row.addStretch(1)
        self.time = QLabel("--")
        self.time.setObjectName("MetricLabel")
        row.addWidget(self.time)
        self.panel.layout.addLayout(row)
        playback = QHBoxLayout()
        playback.setSpacing(8)
        playback.addWidget(self.thumbnail)
        text = QVBoxLayout()
        text.setSpacing(3)
        text.addWidget(self.title)
        text.addWidget(self.body)
        text.addWidget(self.waveform)
        playback.addLayout(text, stretch=1)
        playback.addWidget(self.speed, alignment=Qt.AlignmentFlag.AlignBottom)
        self.panel.layout.addLayout(playback)

    def update_episode(self, episodes: list[EpisodeView]) -> None:
        episode = next((item for item in episodes if item.active), episodes[0] if episodes else None)
        if episode is None:
            self.title.setText("等待新片段")
            self.body.setText("暂无实时数据，当前等待事件流。")
            return
        self.title.setText(summarize_text(episode.title, limit=42))
        self.body.setText(summarize_text(episode.body, limit=110))
        self.body.setToolTip(episode.body)
        self.source.setText(format_source_label(episode.source_label))
        self.source.setToolTip(episode.source_text)
        self.source_internal.setText(episode.source_label)
        apply_tone(self.source, source_tone(episode.source_label))
        self.time.setText(episode.time)


class AISelfNarrativePanelV3(QFrame):
    def __init__(self) -> None:
        super().__init__()
        self.panel = create_panel("AI 自述", subtitle="实时旁白")
        self.panel.setProperty("stage", "true")
        self.setMinimumHeight(216)
        self.setMaximumHeight(226)
        self.panel.layout.setContentsMargins(12, 8, 12, 8)
        self.panel.layout.setSpacing(6)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.panel)
        self.source = create_source_badge("REAL_PYTHON_SNAPSHOT")
        self.source_internal = create_hidden_label("REAL_PYTHON_SNAPSHOT")
        self.panel.layout.addWidget(self.source, alignment=Qt.AlignmentFlag.AlignLeft)
        self.panel.layout.addWidget(self.source_internal)
        quote = QFrame()
        quote.setObjectName("NarrativeQuote")
        quote.setMinimumHeight(60)
        quote.setMaximumHeight(66)
        quote.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum)
        quote_layout = QVBoxLayout(quote)
        quote_layout.setContentsMargins(12, 8, 12, 8)
        quote_layout.setSpacing(2)
        self.quote = QLabel("等待旁白。")
        self.quote.setObjectName("NarrativeText")
        self.quote.setWordWrap(True)
        self.quote.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignTop)
        self.quote.setMinimumHeight(40)
        self.quote.setToolTip("等待旁白。")
        quote_layout.addWidget(self.quote)
        self.panel.layout.addWidget(quote)
        grid = QHBoxLayout()
        grid.setSpacing(8)
        self.understanding = NarrativeField("当前理解")
        self.hesitation = NarrativeField("当前犹豫")
        self.action = NarrativeField("当前行动")
        self.next_condition = NarrativeField("下一步确认条件")
        for card in [self.understanding, self.hesitation, self.action, self.next_condition]:
            grid.addWidget(card, stretch=1)
        self.panel.layout.addLayout(grid)
        self.recap = create_wrapped_label("当前目标：等待事件流。", max_lines=1)
        self.recap.setMaximumHeight(20)
        self.panel.layout.addWidget(self.recap)

    def update_narrative(self, narrative: NarrativeView) -> None:
        self.source.setText(format_source_label(narrative.source_label))
        self.source.setToolTip(narrative.source_text)
        self.source_internal.setText(narrative.source_label)
        apply_tone(self.source, source_tone(narrative.source_label))
        self.quote.setText(f"“{summarize_text(narrative.quote, limit=190)}”")
        self.quote.setToolTip(narrative.quote)
        self.understanding.update_text(narrative.quote, "primary", 76)
        self.hesitation.update_text(_first_display_line(narrative.recap), "warning", 58)
        self.action.update_text(narrative.action, "warning" if "WAIT" in narrative.action or "AUDIT" in narrative.action else "primary", 58)
        self.next_condition.update_text(narrative.next_action, "primary", 58)
        self.recap.setText(f"当前目标：{summarize_text(narrative.current_goal, limit=86)}")
        self.recap.setToolTip(f"{narrative.current_goal}\n\n记忆摘要：{narrative.recap}")


class DecisionTimelineV3(QFrame):
    def __init__(self) -> None:
        super().__init__()
        self.panel = create_panel("决策时间线", subtitle="今日关键事件")
        self.setMinimumHeight(126)
        self.setMaximumHeight(154)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.panel)
        self.row = QHBoxLayout()
        self.row.setSpacing(9)
        self.panel.layout.addLayout(self.row)

    def update_steps(self, steps: list[TimelineStep]) -> None:
        clear_layout(self.row)
        for step in steps[:6]:
            card = QFrame()
            card.setObjectName("V3MetricCard")
            card.setProperty("active", "true" if step.active else "false")
            card.setMinimumWidth(132)
            card.setMaximumHeight(126)
            layout = QVBoxLayout(card)
            layout.setContentsMargins(9, 8, 9, 8)
            layout.setSpacing(5)
            top = QHBoxLayout()
            time = QLabel(readable_value(step.time, "--"))
            time.setObjectName("MetricLabel")
            source = create_source_badge(step.source_label)
            internal = create_hidden_label(step.source_label)
            top.addWidget(time)
            top.addStretch(1)
            top.addWidget(source)
            top.addWidget(internal)
            title = QLabel(summarize_text(step.title, limit=16))
            title.setObjectName("V3CardTitle")
            detail = create_wrapped_label(step.detail, max_lines=2)
            layout.addLayout(top)
            layout.addWidget(title)
            layout.addWidget(detail)
            if step.audit_marker:
                layout.addWidget(create_status_chip("仅审计", "audit"))
            self.row.addWidget(card)
        self.row.addStretch(1)


class MarketPerceptionMapV3(QFrame):
    def __init__(self) -> None:
        super().__init__()
        self.panel = create_panel("市场感知 / 认知地图")
        self.panel.setProperty("stage", "true")
        self.setMinimumHeight(180)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.panel)
        body = QHBoxLayout()
        body.setSpacing(12)
        left = QVBoxLayout()
        head = QHBoxLayout()
        self.symbol = create_status_chip("BTC/USDT", "primary")
        self.alt_symbol = create_status_chip("ETH/USDT", "snapshot")
        self.price = QLabel("--")
        self.price.setObjectName("V3MetricValue")
        self.change = QLabel("0.00%")
        self.change.setObjectName("MetricValue")
        self.ema_fast = QLabel("EMA20 --")
        self.ema_fast.setObjectName("MetricLabel")
        self.ema_slow = QLabel("EMA120 --")
        self.ema_slow.setObjectName("MetricLabel")
        self.chart_note = create_status_chip("回退图形 / 非实时行情", "audit")
        head.addWidget(self.symbol)
        head.addWidget(self.alt_symbol)
        head.addWidget(self.price)
        head.addWidget(self.change)
        head.addWidget(self.ema_fast)
        head.addWidget(self.ema_slow)
        head.addStretch(1)
        head.addWidget(self.chart_note)
        left.addLayout(head)
        self.chart = V3MarketChart()
        left.addWidget(self.chart)
        body.addLayout(left, stretch=5)
        right = QVBoxLayout()
        summary_panel = create_panel("AI 认知摘要")
        self.summary = create_wrapped_label("等待市场认知摘要。", max_lines=6)
        summary_panel.layout.addWidget(self.summary)
        self.metric_grid = QGridLayout()
        self.metric_grid.setSpacing(8)
        summary_panel.layout.addLayout(self.metric_grid)
        right.addWidget(summary_panel)
        body.addLayout(right, stretch=2)
        self.panel.layout.addLayout(body)

    def update_market(self, market: MarketView) -> None:
        self.symbol.setText(market.primary_symbol.replace("-", "/") if market.primary_symbol else "BTC/USDT")
        self.price.setText(readable_value(market.price, "等待行情"))
        self.change.setText(readable_value(market.change, "0.00%"))
        points = market.chart_points or []
        if points:
            self.ema_fast.setText(f"EMA20 {points[-1]:,.2f}")
            avg = sum(points[-min(len(points), 12):]) / min(len(points), 12)
            self.ema_slow.setText(f"EMA120 {avg:,.2f}")
        else:
            self.ema_fast.setText("EMA20 等待")
            self.ema_slow.setText("EMA120 等待")
        apply_tone(self.change, market.change_tone)
        self.chart_note.setText(market.chart_note if market.chart_note else "回退图形 / 非实时行情")
        apply_tone(self.chart_note, "fallback" if market.chart_is_fallback else market.source_tone)
        self.chart.chart_is_fallback = market.chart_is_fallback
        self.chart.set_points(market.chart_points, market.change_tone)
        self.summary.setText("\n".join(f"• {summarize_text(item, limit=68)}" for item in market.summary[:5]))
        clear_layout(self.metric_grid)
        for index, item in enumerate(market.metrics[:4]):
            self.metric_grid.addWidget(create_metric_card(item.label, item.value, item.caption, status=item.tone), index // 2, index % 2)


class RightMonitorStackV3(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self.setObjectName("RightColumn")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)
        self.risk = RiskMonitorPanelV3()
        self.council = MultiAgentCouncilSummaryV3()
        self.counterfactual = CounterfactualPanelV3()
        self.learning = LearningAuditPanelV3()
        self.behavior = BehaviorQualityPanelV3()
        self.exceptions = ExceptionMonitorPanelV3()
        for panel in [self.risk, self.learning, self.behavior, self.exceptions, self.council, self.counterfactual]:
            layout.addWidget(panel)
        layout.addStretch(1)


class RiskMonitorPanelV3(QFrame):
    def __init__(self) -> None:
        super().__init__()
        self.panel = create_panel("风险监控", subtitle="全局健康")
        self.setMinimumHeight(176)
        self.setMaximumHeight(196)
        self.panel.layout.setContentsMargins(11, 8, 11, 8)
        self.panel.layout.setSpacing(6)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.panel)
        self.risk_summary_row = QHBoxLayout()
        self.risk_summary_row.setSpacing(8)
        self.account_label = QLabel("账户总值：暂无数据")
        self.account_label.setObjectName("V3BodyText")
        self.pnl_label = QLabel("今日收益：暂无数据")
        self.pnl_label.setObjectName("V3BodyText")
        self.risk_summary_row.addWidget(self.account_label, stretch=1)
        self.risk_summary_row.addWidget(self.pnl_label, stretch=1)
        self.panel.layout.addLayout(self.risk_summary_row)
        self.source_badge = create_source_badge("REAL_PYTHON_SNAPSHOT")
        self.source_internal = create_hidden_label("REAL_PYTHON_SNAPSHOT")
        self.panel.layout.addWidget(self.source_badge, alignment=Qt.AlignmentFlag.AlignLeft)
        self.panel.layout.addWidget(self.source_internal)
        self.exposure_row = QHBoxLayout()
        self.exposure_row.setSpacing(8)
        self.exposure_label = QLabel("风险暴露 0/100")
        self.exposure_label.setObjectName("V3MetricValue")
        self.health_label = QLabel("RiskSentinel 只读监督")
        self.health_label.setObjectName("V3BodyText")
        self.health_label.setWordWrap(True)
        self.exposure_row.addWidget(self.exposure_label)
        self.exposure_row.addWidget(self.health_label, stretch=1)
        self.panel.layout.addLayout(self.exposure_row)
        self.exposure_bar = QProgressBar()
        self.exposure_bar.setRange(0, 100)
        self.exposure_bar.setValue(0)
        bar_row = QHBoxLayout()
        bar_row.setSpacing(8)
        bar_row.addWidget(self.exposure_bar, stretch=1)
        self.threshold_label = QLabel("低风险阈值 <30%")
        self.threshold_label.setObjectName("SmallText")
        bar_row.addWidget(self.threshold_label)
        self.panel.layout.addLayout(bar_row)
        self.note = create_wrapped_label("风险哨兵保持观察。", max_lines=2)
        self.panel.layout.addWidget(self.note)

    def update_risk(self, risk: RiskView) -> None:
        self.source_badge.setText(format_source_label(risk.source_label))
        self.source_badge.setToolTip(risk.source_text)
        self.source_internal.setText(risk.source_label)
        apply_tone(self.source_badge, source_tone(risk.source_label))
        first = risk.metrics[0] if risk.metrics else None
        second = risk.metrics[1] if len(risk.metrics) > 1 else None
        if first is not None:
            self.account_label.setText(summarize_text(f"{first.label}：{first.value}", limit=28))
            apply_tone(self.account_label, first.tone)
        if second is not None:
            self.pnl_label.setText(summarize_text(f"{second.label}：{second.value}", limit=28))
            apply_tone(self.pnl_label, second.tone)
        self.exposure_label.setText(f"风险暴露 {risk.exposure_text}")
        self.exposure_bar.setValue(max(0, min(100, risk.exposure_score)))
        self.health_label.setText(summarize_text(risk.health_text, limit=58))
        apply_tone(self.exposure_label, risk.tone)
        self.note.setText(summarize_text(risk.sentinel_note or risk.health_text, limit=112))


class MultiAgentCouncilSummaryV3(QFrame):
    def __init__(self) -> None:
        super().__init__()
        self.panel = create_panel("AI内部委员会", subtitle="只读观察")
        self.setMinimumHeight(150)
        self.setMaximumHeight(166)
        self.panel.layout.setContentsMargins(11, 8, 11, 8)
        self.panel.layout.setSpacing(6)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.panel)
        self.grid = QGridLayout()
        self.grid.setSpacing(6)
        self.panel.layout.addLayout(self.grid)
        self.cards = [FixedMetricCard(compact=True) for _ in range(2)]
        for index, card in enumerate(self.cards):
            self.grid.addWidget(card, index // 2, index % 2)
        self.source_badge = create_source_badge("REAL_PYTHON_SNAPSHOT")
        self.source_internal = create_hidden_label("REAL_PYTHON_SNAPSHOT")
        self.audit_badge = create_status_chip("影子模式 / 仅审计", "audit")
        source_row = QHBoxLayout()
        source_row.addWidget(self.source_badge)
        source_row.addWidget(self.source_internal)
        source_row.addWidget(self.audit_badge)
        source_row.addStretch(1)
        self.panel.layout.addLayout(source_row)
        self.summary = create_wrapped_label("--", max_lines=2)
        self.risk = create_wrapped_label("--", max_lines=1)
        self.panel.layout.addWidget(self.summary)
        self.panel.layout.addWidget(self.risk)

    def update_council(self, council: CouncilView) -> None:
        self.source_badge.setText(format_source_label(council.source_label))
        self.source_badge.setToolTip(council.source_text)
        self.source_internal.setText(council.source_label)
        apply_tone(self.source_badge, source_tone(council.source_label))
        self.audit_badge.setText(council.audit_marker or "影子模式 / 仅审计")
        items = [
            ("首席仲裁", council.final_action or council.status, council.status, "positive" if council.active else "warning"),
            ("内部冲突", council.conflict, "冲突分数", "warning"),
        ]
        for index, (title, value, subtitle, tone) in enumerate(items):
            self.cards[index].update_card(title, value, subtitle, tone, None, 20)
        self.summary.setText(summarize_text(f"共识：{council.consensus}；支持：{_compact_agent_text(council.winning_agents)}", limit=68))
        self.summary.setToolTip(council.summary)
        self.risk.setText(summarize_text(f"反对：{_compact_agent_text(council.dissenting_agents)}；{council.risk_note}", limit=68))
        self.risk.setToolTip(f"{council.risk_note}\n{council.summary}")


class CounterfactualPanelV3(QFrame):
    def __init__(self) -> None:
        super().__init__()
        self.panel = create_panel("反事实复盘", subtitle="为什么等待")
        self.setMinimumHeight(122)
        self.setMaximumHeight(142)
        self.panel.layout.setContentsMargins(11, 8, 11, 8)
        self.panel.layout.setSpacing(6)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.panel)
        self.grid = QGridLayout()
        self.grid.setSpacing(8)
        self.source_badge = create_source_badge("REAL_PYTHON_SNAPSHOT")
        self.source_internal = create_hidden_label("REAL_PYTHON_SNAPSHOT")
        self.panel.layout.addWidget(self.source_badge, alignment=Qt.AlignmentFlag.AlignLeft)
        self.panel.layout.addWidget(self.source_internal)
        self.panel.layout.addLayout(self.grid)

    def update_counterfactual(self, counterfactual: CounterfactualView) -> None:
        self.source_badge.setText(format_source_label(counterfactual.source_label))
        self.source_badge.setToolTip(counterfactual.source_text)
        self.source_internal.setText(counterfactual.source_label)
        apply_tone(self.source_badge, source_tone(counterfactual.source_label))
        clear_layout(self.grid)
        items = [
            ("实际选择", counterfactual.actual_action, "只读复盘", "primary"),
            ("如果交易", counterfactual.if_trade, "未发生真实交易", "warning"),
            ("如果等待", counterfactual.if_wait, "等待路径评估", "primary"),
            ("后悔分数", counterfactual.regret_score, counterfactual.conclusion, "warning"),
        ]
        for index, (title, value, subtitle, tone) in enumerate(items):
            stat = CompactStat(title, value, subtitle, tone)
            stat.setMinimumHeight(48)
            stat.setMaximumHeight(56)
            self.grid.addWidget(stat, index // 2, index % 2)


class LearningAuditPanelV3(QFrame):
    def __init__(self) -> None:
        super().__init__()
        self.panel = create_panel("学习审计 / 今日成长", subtitle="display-only")
        self.setMinimumHeight(112)
        self.setMaximumHeight(128)
        self.panel.layout.setContentsMargins(11, 8, 11, 8)
        self.panel.layout.setSpacing(6)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.panel)
        self.host = QVBoxLayout()
        self.host.setSpacing(6)
        self.source_badge = create_source_badge("REAL_PYTHON_SNAPSHOT")
        self.source_internal = create_hidden_label("REAL_PYTHON_SNAPSHOT")
        self.display_badge = create_status_chip("学习更新：仅观察", "audit")
        source_row = QHBoxLayout()
        source_row.addWidget(self.source_badge)
        source_row.addWidget(self.source_internal)
        source_row.addWidget(self.display_badge)
        source_row.addStretch(1)
        self.panel.layout.addLayout(source_row)
        self.panel.layout.addLayout(self.host)

    def update_learning(self, learning: LearningView) -> None:
        self.source_badge.setText(format_source_label(learning.source_label))
        self.source_badge.setToolTip(learning.source_text)
        self.source_internal.setText(learning.source_label)
        apply_tone(self.source_badge, source_tone(learning.source_label))
        self.display_badge.setText(learning.display_note)
        clear_layout(self.host)
        row = QHBoxLayout()
        row.setSpacing(8)
        sections = [
            ("触发理由", learning.patterns),
            ("操作纪要", learning.suggestions),
        ]
        for title, items in sections:
            text = "\n".join(f"• {summarize_text(item, limit=42)}" for item in items[:2]) if items else "暂无实时数据"
            card = CompactStat(title, text, "display-only", "primary")
            card.setMinimumHeight(54)
            card.setMaximumHeight(62)
            row.addWidget(card)
        self.host.addLayout(row)


class BehaviorQualityPanelV3(QFrame):
    def __init__(self) -> None:
        super().__init__()
        self.panel = create_panel("人格特征 / 行为质量", subtitle="稳定")
        self.setMinimumHeight(132)
        self.setMaximumHeight(150)
        self.panel.layout.setContentsMargins(11, 8, 11, 8)
        self.panel.layout.setSpacing(4)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.panel)
        self.grid = QGridLayout()
        self.grid.setHorizontalSpacing(8)
        self.grid.setVerticalSpacing(0)
        self.panel.layout.addLayout(self.grid)
        self.detail = QLabel("--")
        self.detail.setObjectName("SmallText")
        self.detail.setWordWrap(False)
        self.detail.setMaximumHeight(18)
        self.panel.layout.addWidget(self.detail)

    def update_behavior(self, behavior: BehaviorView) -> None:
        clear_layout(self.grid)
        for index, gauge in enumerate(behavior.gauges[:4]):
            stat = V3CircularGauge(gauge.label, gauge.value, gauge.progress or 0, gauge.tone)
            stat.setToolTip(gauge.delta)
            self.grid.addWidget(stat, index // 4, index % 4)
        traits = " / ".join(behavior.traits[:4])
        self.detail.setText(summarize_text(f"核心特质：{traits}    当前风格：{behavior.style}", limit=74))
        self.detail.setToolTip(f"核心特质：{traits}\n当前风格：{behavior.style}")


class ExceptionMonitorPanelV3(QFrame):
    def __init__(self) -> None:
        super().__init__()
        self.panel = create_panel("异常监控", subtitle="自动恢复")
        self.setMinimumHeight(92)
        self.setMaximumHeight(106)
        self.panel.layout.setContentsMargins(11, 8, 11, 8)
        self.panel.layout.setSpacing(6)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.panel)
        self.grid = QGridLayout()
        self.grid.setSpacing(8)
        self.panel.layout.addLayout(self.grid)
        self.cards = [FixedMetricCard(compact=True) for _ in range(4)]
        for index, card in enumerate(self.cards):
            self.grid.addWidget(card, index // 2, index % 2)

    def update_exceptions(self, exceptions: ExceptionView) -> None:
        for index, item in enumerate(exceptions.metrics[:4]):
            self.cards[index].update_card(item.label, item.value, item.caption or exceptions.recovery, item.tone, None, 20)


class EpisodeTimelineV3(QFrame):
    def __init__(self) -> None:
        super().__init__()
        self.panel = create_panel("剧集回放 / 决策日志", subtitle="时间线回放")
        self.setMinimumHeight(170)
        self.setMaximumHeight(186)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.panel.layout.setContentsMargins(12, 8, 12, 8)
        self.panel.layout.setSpacing(6)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.panel)
        self.scroll = QScrollArea()
        self.scroll.setMinimumHeight(112)
        self.scroll.setWidgetResizable(True)
        self.scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAsNeeded)
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.host = QWidget()
        self.host.setMinimumHeight(110)
        self.row = QHBoxLayout(self.host)
        self.row.setContentsMargins(0, 0, 0, 0)
        self.row.setSpacing(10)
        self.scroll.setWidget(self.host)
        self.panel.layout.addWidget(self.scroll)

    def update_episodes(self, episodes: list[EpisodeView]) -> None:
        clear_layout(self.row)
        for episode in episodes[:8]:
            self.row.addWidget(create_scene_card(episode))
        self.row.addStretch(1)


class MissionControlPageV3(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self.setObjectName("MissionControlRoot")
        self.setMinimumSize(1440, 850)
        self.top_bar = V3TopStatusBar()
        self.profile = AIProfilePanelV3()
        self.vitals = VitalsGridV3()
        self.positions = PositionOverviewV3()
        self.watchlist = WatchlistPanelV3()
        self.now_playing = CurrentPlaybackPanelV3()
        self.narrative = AISelfNarrativePanelV3()
        self.timeline = DecisionTimelineV3()
        self.market = MarketPerceptionMapV3()
        self.right_stack = RightMonitorStackV3()
        self.risk = self.right_stack.risk
        self.council = self.right_stack.council
        self.counterfactual = self.right_stack.counterfactual
        self.learning = self.right_stack.learning
        self.behavior = self.right_stack.behavior
        self.exceptions = self.right_stack.exceptions
        self.episodes = EpisodeTimelineV3()
        self.current_model: MissionControlViewModel | None = None
        self._last_render_signature = ""
        self._full_update_count = 0
        self._layout_ready = False
        self._build_layout()
        self.profile.agent_selector.currentIndexChanged.connect(self._agent_selection_changed)
        self._layout_ready = True

    def _build_layout(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(12, 8, 12, 10)
        root.setSpacing(10)
        root.addWidget(self.top_bar)
        main = QHBoxLayout()
        main.setSpacing(12)

        self.left_host = QWidget()
        self.left_host.setObjectName("LeftColumn")
        self.left_host.setMinimumWidth(360)
        self.left_host.setMaximumWidth(390)
        left = QVBoxLayout(self.left_host)
        left.setContentsMargins(0, 0, 0, 0)
        left.setSpacing(9)
        for panel in [self.profile, self.vitals, self.positions, self.watchlist, self.now_playing]:
            left.addWidget(panel)
        left.addStretch(1)
        self.left_scroll = QScrollArea()
        self.left_scroll.setObjectName("LeftColumn")
        self.left_scroll.setWidgetResizable(True)
        self.left_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.left_scroll.setWidget(self.left_host)
        main.addWidget(self.left_scroll, stretch=22)

        self.center_stage = QWidget()
        self.center_stage.setObjectName("CenterStage")
        center = QVBoxLayout(self.center_stage)
        center.setContentsMargins(0, 0, 0, 0)
        center.setSpacing(10)
        center.addWidget(self.narrative, stretch=0)
        center.addWidget(self.timeline, stretch=0)
        center.addWidget(self.market, stretch=1)
        self.bottom_timeline = self.episodes
        self.bottom_timeline.setObjectName("BottomEpisodeTimeline")
        center.addWidget(self.bottom_timeline, stretch=0)
        main.addWidget(self.center_stage, stretch=52)

        self.right_scroll = QScrollArea()
        self.right_scroll.setObjectName("RightColumn")
        self.right_scroll.setWidgetResizable(True)
        self.right_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.right_stack.setMinimumWidth(420)
        self.right_stack.setMaximumWidth(470)
        self.right_scroll.setWidget(self.right_stack)
        main.addWidget(self.right_scroll, stretch=26)

        root.addLayout(main, stretch=1)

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

    def update_view(self, model: MissionControlViewModel) -> None:
        self.current_model = model
        signature = self._render_signature(model)
        if signature == self._last_render_signature:
            self.top_bar.update_view(model)
            return
        self._last_render_signature = signature
        self._full_update_count += 1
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
        self.council.update_council(model.council)
        self.counterfactual.update_counterfactual(model.counterfactual)
        self.learning.update_learning(model.learning)
        self.behavior.update_behavior(model.behavior)
        self.exceptions.update_exceptions(model.exceptions)
        self.episodes.update_episodes(model.episodes)

    @staticmethod
    def _render_signature(model: MissionControlViewModel) -> str:
        parts = [
            model.selected_agent_id,
            model.source_label,
            model.stage,
            model.market_mood,
            model.personality,
            model.risk_level,
            model.online_status,
            model.narrative.quote,
            model.narrative.current_goal,
            model.narrative.next_action,
            "|".join(f"{item.label}:{item.value}:{item.delta}:{item.progress}" for item in model.vitals),
            "|".join(f"{item.symbol}:{item.state_label}:{item.current_price}:{item.pnl}:{item.data_source}" for item in model.positions),
            "|".join(f"{item.symbol}:{item.price}:{item.day_change}" for item in model.watchlist),
            "|".join(f"{item.title}:{item.detail}:{item.source_label}" for item in model.timeline),
            f"{model.market.primary_symbol}:{model.market.price}:{model.market.change}:{model.market.chart_note}:{model.market.chart_points[-6:]}",
            "|".join(f"{item.title}:{item.body}:{item.source_label}:{item.audit_marker}" for item in model.episodes),
            "|".join(f"{item.label}:{item.value}:{item.caption}:{item.progress}" for item in model.risk.metrics),
            f"{model.risk.exposure_score}:{model.risk.health_text}:{model.risk.source_label}:{model.risk.sentinel_note}",
            f"{model.council.status}:{model.council.summary}:{model.council.risk_note}:{model.council.source_label}",
            f"{model.counterfactual.actual_action}:{model.counterfactual.if_trade}:{model.counterfactual.if_wait}:{model.counterfactual.regret_score}:{model.counterfactual.source_label}",
            "|".join(model.learning.patterns + model.learning.suggestions + model.learning.versions),
            "|".join(f"{item.label}:{item.value}:{item.progress}" for item in model.behavior.gauges),
            "|".join(f"{item.label}:{item.value}:{item.caption}" for item in model.exceptions.metrics),
        ]
        return "\n".join(str(part) for part in parts)
