from __future__ import annotations

from html import escape
from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

from trading_system.mission_control.models import BrainLog, LearningAudit, MissionControlSnapshot, PositionRisk


def _is_active_position(position: PositionRisk) -> bool:
    return position.direction not in {"--", "", "等待"}


def _tone_for_number(value: str) -> str:
    text = value.strip()
    if text.startswith("+"):
        return "positive"
    if text.startswith("-"):
        return "negative"
    return "neutral"


def _apply_tone(label: QLabel, tone: str) -> None:
    label.setProperty("tone", tone)
    label.style().unpolish(label)
    label.style().polish(label)


def _action_signal(snapshot: MissionControlSnapshot) -> tuple[str, str]:
    active_positions = [position for position in snapshot.positions if _is_active_position(position)]
    if snapshot.risk_center.auto_stop_status != "正常":
        return "暂停开仓 / 风控观察", "negative"
    for position in active_positions:
        suggestion = position.suggestion
        if "减" in suggestion:
            return "减仓", "warning"
        if "平" in suggestion:
            return "平仓", "negative"
        if "加" in suggestion:
            return "加仓", "positive"
    if active_positions:
        return "继续持有", "positive"
    advice = snapshot.decision.get("AI建议", "WAIT（等待）")
    if "BUY" in advice or "SELL" in advice:
        return "准备开仓", "positive"
    if "REDUCE" in advice:
        return "减仓", "warning"
    return "观望", "neutral"


def _latest_symbol_brief(logs: list[BrainLog], symbol: str) -> str:
    for log in logs:
        text = f"{log.title} {log.detail}"
        if symbol in text:
            return f"{log.title} / {log.detail or '等待更多证据'}"
    return "等待信号 / 暂无高确定性触发"


def _clear_layout(layout: QHBoxLayout | QVBoxLayout | QGridLayout) -> None:
    while layout.count():
        item = layout.takeAt(0)
        widget = item.widget()
        child_layout = item.layout()
        if widget:
            widget.deleteLater()
        elif child_layout:
            _clear_layout(child_layout)


class Panel(QFrame):
    def __init__(self, title: str = "", subtitle: str = "", parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setObjectName("Panel")
        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(10, 8, 10, 8)
        self.layout.setSpacing(6)
        if title:
            header = QHBoxLayout()
            header.setSpacing(8)
            marker = QLabel("●")
            marker.setObjectName("PanelMarker")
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


class MetricTile(QFrame):
    def __init__(self, title: str, value: str = "--", compact: bool = False) -> None:
        super().__init__()
        self.setObjectName("MetricTile")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(7, 4 if compact else 6, 7, 4 if compact else 6)
        layout.setSpacing(1)
        self.title = QLabel(title)
        self.title.setObjectName("FieldLabel")
        self.value = QLabel(value)
        self.value.setObjectName("MetricValue")
        self.value.setWordWrap(True)
        layout.addWidget(self.title)
        layout.addWidget(self.value)

    def set_value(self, value: str, tone: str = "neutral") -> None:
        self.value.setText(value)
        _apply_tone(self.value, tone)


class MetricGrid(Panel):
    def __init__(self, title: str, subtitle: str, fields: list[tuple[str, str]], columns: int = 3) -> None:
        super().__init__(title, subtitle)
        self.columns = columns
        self.tiles: dict[str, MetricTile] = {}
        self.grid = QGridLayout()
        self.grid.setSpacing(6)
        self.layout.addLayout(self.grid)
        for index, (key, label) in enumerate(fields):
            tile = MetricTile(label, compact=True)
            self.tiles[key] = tile
            row, column = divmod(index, columns)
            self.grid.addWidget(tile, row, column)

    def set_metric(self, key: str, value: str, tone: str = "neutral") -> None:
        tile = self.tiles.get(key)
        if tile:
            tile.set_value(value, tone)


class StatusStrip(QFrame):
    def __init__(self) -> None:
        super().__init__()
        self.setObjectName("StatusStrip")
        self.tiles: dict[str, MetricTile] = {}
        layout = QHBoxLayout(self)
        layout.setContentsMargins(8, 6, 8, 6)
        layout.setSpacing(6)
        for key, title in [
            ("ai_status", "AI状态"),
            ("task", "当前任务"),
            ("uptime", "运行时间"),
            ("cpu", "CPU"),
            ("memory", "内存"),
            ("threads", "线程数"),
            ("websocket", "WebSocket"),
            ("api", "API状态"),
        ]:
            tile = MetricTile(title, compact=True)
            tile.setObjectName("StatusTile")
            self.tiles[key] = tile
            layout.addWidget(tile, stretch=2 if key in {"task", "memory"} else 1)

    def set_metric(self, key: str, value: str, tone: str = "neutral") -> None:
        tile = self.tiles.get(key)
        if tile:
            tile.set_value(value, tone)

    def update_snapshot(self, snapshot: MissionControlSnapshot) -> None:
        top = snapshot.top_status
        status_text = {
            "运行": "🟢 运行",
            "学习": "🟡 学习",
            "回测": "🟠 研究",
            "暂停": "🔴 暂停",
            "异常": "⚫ 异常",
        }.get(top.ai_status, top.ai_status)
        status_tone = {
            "运行": "positive",
            "学习": "warning",
            "回测": "warning",
            "暂停": "negative",
            "异常": "neutral",
        }.get(top.ai_status, "neutral")
        self.set_metric("ai_status", status_text, status_tone)
        self.set_metric("task", top.current_task)
        self.set_metric("uptime", top.uptime)
        self.set_metric("cpu", top.cpu)
        self.set_metric("memory", top.memory)
        self.set_metric("threads", top.threads)
        self.set_metric("websocket", top.websocket, "positive" if top.websocket == "运行" else "negative")
        self.set_metric("api", top.api_status, "positive" if top.api_status == "正常" else "warning")


class AccountCenter(MetricGrid):
    def __init__(self) -> None:
        super().__init__(
            "账户中心",
            "收益质量",
            [
                ("total_equity", "总权益"),
                ("today_pnl", "今日收益"),
                ("cumulative_pnl", "累计收益"),
                ("max_drawdown", "最大回撤"),
                ("sharpe", "夏普"),
                ("calmar", "Calmar"),
                ("sortino", "Sortino"),
                ("win_rate", "胜率"),
                ("profit_loss_ratio", "盈亏比"),
                ("fee_ratio", "手续费占比"),
                ("funding_fee_ratio", "资金费率占比"),
            ],
            columns=3,
        )

    def update_snapshot(self, snapshot: MissionControlSnapshot) -> None:
        data = snapshot.account_center
        self.set_metric("total_equity", data.total_equity)
        self.set_metric("today_pnl", data.today_pnl, _tone_for_number(data.today_pnl))
        self.set_metric("cumulative_pnl", data.cumulative_pnl, _tone_for_number(data.cumulative_pnl))
        self.set_metric("max_drawdown", data.max_drawdown, "warning")
        self.set_metric("sharpe", data.sharpe)
        self.set_metric("calmar", data.calmar)
        self.set_metric("sortino", data.sortino)
        self.set_metric("win_rate", data.win_rate)
        self.set_metric("profit_loss_ratio", data.profit_loss_ratio)
        self.set_metric("fee_ratio", data.fee_ratio)
        self.set_metric("funding_fee_ratio", data.funding_fee_ratio)


class RiskCenter(MetricGrid):
    def __init__(self) -> None:
        super().__init__(
            "风控中心",
            "风险预算",
            [
                ("var95", "VAR95"),
                ("cvar95", "CVAR95"),
                ("liquidation_probability", "爆仓概率"),
                ("recommended_leverage", "推荐杠杆"),
                ("recommended_position", "推荐仓位"),
                ("consecutive_losses", "连续亏损次数"),
                ("max_allowed_loss", "最大允许亏损"),
                ("today_risk_budget", "今日风险预算"),
                ("auto_stop_status", "自动停机状态"),
            ],
            columns=3,
        )

    def update_snapshot(self, snapshot: MissionControlSnapshot) -> None:
        data = snapshot.risk_center
        self.set_metric("var95", data.var95)
        self.set_metric("cvar95", data.cvar95)
        self.set_metric("liquidation_probability", data.liquidation_probability, "warning" if data.liquidation_probability != "0.00%" else "positive")
        self.set_metric("recommended_leverage", data.recommended_leverage)
        self.set_metric("recommended_position", data.recommended_position)
        self.set_metric("consecutive_losses", data.consecutive_losses, "warning" if data.consecutive_losses not in {"0", "--"} else "positive")
        self.set_metric("max_allowed_loss", data.max_allowed_loss)
        self.set_metric("today_risk_budget", data.today_risk_budget)
        self.set_metric("auto_stop_status", data.auto_stop_status, "positive" if data.auto_stop_status == "正常" else "negative")


class ExceptionCenter(MetricGrid):
    def __init__(self) -> None:
        super().__init__(
            "异常中心",
            "自动恢复",
            [
                ("api_exceptions", "API异常"),
                ("websocket_exceptions", "WebSocket异常"),
                ("thread_exceptions", "线程异常"),
                ("trade_exceptions", "交易异常"),
                ("risk_exceptions", "风控异常"),
                ("reconnect_records", "自动重连记录"),
            ],
            columns=3,
        )

    def update_snapshot(self, snapshot: MissionControlSnapshot) -> None:
        data = snapshot.exception_center
        for key in [
            "api_exceptions",
            "websocket_exceptions",
            "thread_exceptions",
            "trade_exceptions",
            "risk_exceptions",
            "reconnect_records",
        ]:
            value = str(getattr(data, key))
            tone = "positive" if value.startswith("0 ") or value.startswith("无") else "warning"
            self.set_metric(key, value, tone)


class ActionSignalBar(QFrame):
    def __init__(self) -> None:
        super().__init__()
        self.setObjectName("ActionSignalBar")
        self.tiles: dict[str, MetricTile] = {}
        layout = QHBoxLayout(self)
        layout.setContentsMargins(8, 7, 8, 7)
        layout.setSpacing(7)
        for key, title in [
            ("signal", "操作信号"),
            ("market", "趋势评分"),
            ("trade", "交易评分"),
            ("risk", "风控评分"),
            ("next", "下一步"),
        ]:
            tile = MetricTile(title, compact=True)
            tile.setObjectName("SignalTile")
            self.tiles[key] = tile
            layout.addWidget(tile, stretch=3 if key == "next" else 1)

    def update_snapshot(self, snapshot: MissionControlSnapshot) -> None:
        signal, tone = _action_signal(snapshot)
        self.tiles["signal"].set_value(signal, tone)
        self.tiles["market"].set_value(snapshot.decision.get("市场评分", snapshot.overview.market_score))
        self.tiles["trade"].set_value(snapshot.decision.get("交易评分", "--"))
        risk_score = snapshot.decision.get("风险评分", "--")
        self.tiles["risk"].set_value(risk_score, "warning" if str(risk_score).isdigit() and int(risk_score) >= 55 else "positive")
        self.tiles["next"].set_value(snapshot.decision.get("预计下一动作", "--"))


class NarrativeHeader(QWidget):
    def __init__(self) -> None:
        super().__init__()
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)

        identity = QFrame()
        identity.setObjectName("IdentityPlate")
        identity_layout = QVBoxLayout(identity)
        identity_layout.setContentsMargins(16, 12, 16, 12)
        identity_layout.setSpacing(4)
        self.status = QLabel("Mission Control 正在唤醒 AI 交易员")
        self.status.setObjectName("NarrativeStatus")
        self.identity_line = QLabel("只观察，不人工下单。所有策略修改等待人工批准。")
        self.identity_line.setObjectName("IdentityLine")
        identity_layout.addWidget(self.status)
        identity_layout.addWidget(self.identity_line)

        narrative_box = QFrame()
        narrative_box.setObjectName("NarrativeBox")
        narrative_layout = QVBoxLayout(narrative_box)
        narrative_layout.setContentsMargins(16, 12, 16, 12)
        narrative_layout.setSpacing(5)
        caption = QLabel("AI 自述")
        caption.setObjectName("SectionCaption")
        self.narrative = QLabel("等待第一条策略状态。")
        self.narrative.setObjectName("NarrativeText")
        self.narrative.setWordWrap(True)
        narrative_layout.addWidget(caption)
        narrative_layout.addWidget(self.narrative)

        layout.addWidget(identity, stretch=4)
        layout.addWidget(narrative_box, stretch=7)

    def update_snapshot(self, snapshot: MissionControlSnapshot) -> None:
        top = snapshot.top_status
        overview = snapshot.overview
        decision = snapshot.decision
        status_marker = {
            "运行": "●",
            "学习": "●",
            "回测": "●",
            "暂停": "●",
            "异常": "●",
        }.get(top.ai_status, "●")
        self.status.setText(
            f"{status_marker} {top.ai_status}  /  {top.current_agent}  /  {top.current_task}"
        )
        self.status.setProperty("state", self._state_name(top.ai_status))
        self.status.style().unpolish(self.status)
        self.status.style().polish(self.status)
        self.identity_line.setText(
            f"API：{top.api_status}    WebSocket：{top.websocket}    运行时间：{top.uptime}"
        )

        active_positions = [position for position in snapshot.positions if _is_active_position(position)]
        advice = decision.get("AI建议", "WAIT（等待）")
        explanation = decision.get("AI解释", "等待更多样本。")
        next_action = decision.get("预计下一动作", "继续观察 BTC/ETH。")
        if active_positions:
            first = active_positions[0]
            text = (
                f"我正在管理 {first.symbol} {first.direction} {first.leverage} 仓位，"
                f"持仓金额 {first.position_value}，当前浮动盈亏 {first.pnl}，风险分 {first.risk_score}。"
                f"我的建议是 {first.suggestion}。WHY（原因）：{explanation} "
                f"NEXT（下一步）：{next_action}"
            )
        else:
            text = (
                f"我现在没有强行交易，正在 {top.current_task}。"
                f"市场评分 {overview.market_score}，AI 信心 {overview.ai_confidence}，"
                f"当前动作是 {advice}。WHY（原因）：{explanation} "
                f"NEXT（下一步）：{next_action}"
            )
        self.narrative.setText(text)

    def _state_name(self, value: str) -> str:
        return {
            "运行": "running",
            "学习": "learning",
            "回测": "researching",
            "暂停": "paused",
            "异常": "error",
        }.get(value, "neutral")


class BrainConsole(Panel):
    def __init__(self) -> None:
        super().__init__("AI Brain（AI大脑）", "实时思维流")
        self.logs: list[BrainLog] = []
        self.snapshot: MissionControlSnapshot | None = None
        self.collapsed = False
        self.current_signal = "观望"
        self._last_signature: tuple[object, ...] | None = None

        toolbar = QHBoxLayout()
        toolbar.setSpacing(8)
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("搜索 AI 思维、币种、原因")
        self.filter_input = QLineEdit()
        self.filter_input.setPlaceholderText("过滤 Agent / 分类")
        self.collapse_button = QPushButton("折叠")
        self.export_button = QPushButton("导出")
        toolbar.addWidget(self.search_input, 2)
        toolbar.addWidget(self.filter_input, 1)
        toolbar.addWidget(self.collapse_button)
        toolbar.addWidget(self.export_button)
        self.layout.addLayout(toolbar)

        self.signal_bar = ActionSignalBar()
        self.layout.addWidget(self.signal_bar)

        self.console = QTextEdit()
        self.console.setObjectName("BrainConsole")
        self.console.setReadOnly(True)
        self.console.setMinimumHeight(340)
        self.layout.addWidget(self.console, stretch=1)

        self.detail = QLabel("这里显示 AI 的判断链：它看到了什么、为什么拒绝或等待、下一步准备做什么。")
        self.detail.setObjectName("SubtleText")
        self.detail.setWordWrap(True)
        self.layout.addWidget(self.detail)

        self.search_input.textChanged.connect(self.render)
        self.filter_input.textChanged.connect(self.render)
        self.collapse_button.clicked.connect(self.toggle_collapsed)
        self.export_button.clicked.connect(self.export_logs)

    def update_snapshot(self, snapshot: MissionControlSnapshot) -> None:
        signal = _action_signal(snapshot)[0]
        signature = (
            tuple((log.timestamp, log.agent, log.title, log.detail, log.category) for log in snapshot.brain_logs[:100]),
            signal,
            snapshot.overview.ai_confidence,
            snapshot.decision.get("预计下一动作", "--"),
        )
        if signature == self._last_signature:
            return
        self._last_signature = signature
        self.snapshot = snapshot
        self.logs = snapshot.brain_logs[:100]
        self.signal_bar.update_snapshot(snapshot)
        self.current_signal = signal
        self.render()

    def toggle_collapsed(self) -> None:
        self.collapsed = not self.collapsed
        self.collapse_button.setText("展开" if self.collapsed else "折叠")
        self.render()

    def render(self) -> None:
        query = self.search_input.text().strip().lower()
        filter_text = self.filter_input.text().strip().lower()
        visible: list[BrainLog] = []
        for log in self.logs:
            text = f"{log.timestamp} {log.agent} {log.title} {log.detail} {log.category}".lower()
            if query and query not in text:
                continue
            if filter_text and filter_text not in f"{log.agent} {log.category}".lower():
                continue
            visible.append(log)
        if self.collapsed:
            visible = visible[:24]

        blocks = [self._render_log(log) for log in visible]
        html = """
        <html>
        <head>
        <style>
        body {{ background: #f7faff; color: #172033; font-family: "Microsoft YaHei", "Segoe UI", Arial; }}
        .brain-row {{
            margin: 0 0 12px 0;
            padding: 13px 15px;
            background: #ffffff;
            border: 1px solid #d9e5f2;
            border-left: 3px solid #1677ff;
            border-radius: 8px;
        }}
        .brain-row.compact {{ padding: 9px 12px; border-left: 3px solid #8aa4c2; }}
        .time {{ color: #6b7a90; font-size: 12px; margin-right: 10px; }}
        .agent {{ color: #10233f; font-weight: 700; margin-right: 10px; }}
        .tag {{
            color: #ffffff;
            background: #1677ff;
            border-radius: 5px;
            padding: 2px 7px;
            margin-left: 8px;
            font-weight: 700;
        }}
        h3 {{ color: #101828; margin: 8px 0 8px 0; font-size: 16px; }}
        p {{ color: #475467; margin: 5px 0; line-height: 145%; }}
        b {{ color: #10233f; }}
        .muted {{ color: #667085; }}
        </style>
        </head>
        <body>
        {blocks}
        </body>
        </html>
        """.format(blocks="\n".join(blocks) or "<p class='muted'>暂无 AI 思维日志。</p>")
        self.console.setHtml(html)
        self.console.verticalScrollBar().setValue(self.console.verticalScrollBar().minimum())

    def _render_log(self, log: BrainLog) -> str:
        confidence = self.snapshot.overview.ai_confidence if self.snapshot else "--"
        next_action = self.snapshot.decision.get("预计下一动作", "--") if self.snapshot else "--"
        position_reason = self._position_reason()
        title = escape(log.title)
        detail = escape(log.detail or "无补充信息。")
        category = escape(log.category)
        agent = escape(log.agent)
        timestamp = escape(log.timestamp)
        if self.collapsed:
            return (
                "<div class='brain-row compact'>"
                f"<span class='time'>{timestamp}</span>"
                f"<span class='agent'>{agent}</span>"
                f"<b>{title}</b>"
                f"<span class='tag'>{category}</span>"
                "</div>"
            )
        return (
            "<div class='brain-row'>"
            f"<div><span class='time'>{timestamp}</span> <span class='agent'>{agent}</span> "
            f"<span class='tag'>{category}</span></div>"
            f"<h3>{title}</h3>"
            f"<p><b>操作信号：</b>{escape(self.current_signal)}</p>"
            f"<p><b>WHY（原因）：</b>{detail}</p>"
            f"<p><b>Position（仓位）：</b>{escape(position_reason)}</p>"
            f"<p><b>Evidence（证据）：</b>OKX 账户、持仓、成交、信号与研究样本。</p>"
            f"<p><b>Confidence（信心）：</b>{escape(confidence)}</p>"
            f"<p><b>NEXT（下一步）：</b>{escape(next_action)}</p>"
            "</div>"
        )

    def _position_reason(self) -> str:
        if not self.snapshot:
            return "--"
        active = [position for position in self.snapshot.positions if _is_active_position(position)]
        if not active:
            return "当前空仓，推荐仓位为 0%，等待有效信号。"
        items = []
        for position in active[:3]:
            items.append(
                f"{position.symbol} 当前金额 {position.position_value}，推荐仓位 {position.recommended_size}，"
                f"推荐杠杆 {position.recommended_leverage}；原因：{position.recommendation_reason}"
            )
        return " | ".join(items)

    def export_logs(self) -> None:
        path = Path("策略交易日志") / "mission_control_brain_export.txt"
        path.parent.mkdir(parents=True, exist_ok=True)
        lines = [
            f"{log.timestamp} {log.agent} {log.title} {log.detail} {log.category}"
            for log in self.logs
        ]
        path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        self.detail.setText(f"已导出：{path}")


class PulseWidget(Panel):
    def __init__(self) -> None:
        super().__init__("Pulse（脉搏）", "3秒状态")
        self.values: dict[str, QLabel] = {}
        grid = QGridLayout()
        grid.setHorizontalSpacing(10)
        grid.setVerticalSpacing(12)
        for row, (key, title) in enumerate(
            [
                ("today_pnl", "今日收益"),
                ("equity", "总资产"),
                ("risk", "风险"),
                ("confidence", "AI信心"),
                ("advice", "当前"),
                ("next", "预计"),
            ]
        ):
            title_label = QLabel(title)
            title_label.setObjectName("FieldLabel")
            value_label = QLabel("--")
            value_label.setWordWrap(True)
            value_label.setObjectName("PulseValue")
            self.values[key] = value_label
            grid.addWidget(title_label, row, 0)
            grid.addWidget(value_label, row, 1)
        self.layout.addLayout(grid)

    def update_snapshot(self, snapshot: MissionControlSnapshot) -> None:
        positions = [position for position in snapshot.positions if _is_active_position(position)]
        risk = "低"
        if any(position.risk_level in {"高", "危险"} for position in positions):
            risk = "高"
        elif any(position.risk_level == "中" for position in positions):
            risk = "中"
        self.values["today_pnl"].setText(snapshot.overview.today_pnl)
        self.values["equity"].setText(snapshot.overview.total_equity)
        self.values["risk"].setText(risk)
        self.values["confidence"].setText(snapshot.overview.ai_confidence)
        self.values["advice"].setText(snapshot.decision.get("AI建议", "WAIT（等待）"))
        self.values["next"].setText(snapshot.decision.get("预计下一动作", "--"))
        _apply_tone(self.values["today_pnl"], _tone_for_number(snapshot.overview.today_pnl))
        _apply_tone(self.values["risk"], "negative" if risk == "高" else "warning" if risk == "中" else "positive")


class AgentCards(Panel):
    def __init__(self) -> None:
        super().__init__("Agent 状态（AI成员）", "谁在工作")
        self.cards: dict[str, QPushButton] = {}
        self.detail = QLabel("选择一个 Agent，查看它正在观察什么。")
        self.detail.setObjectName("SubtleText")
        self.detail.setWordWrap(True)
        for key in ["TraderAgent", "ResearchAgent", "RiskAgent", "OptimizerAgent"]:
            button = QPushButton()
            button.setObjectName("AgentCard")
            button.setCheckable(False)
            button.clicked.connect(lambda _checked=False, agent=key: self.show_detail(agent))
            self.cards[key] = button
            self.layout.addWidget(button)
        self.layout.addWidget(self.detail)
        self._details: dict[str, str] = {}

    def update_snapshot(self, snapshot: MissionControlSnapshot) -> None:
        top = snapshot.top_status
        has_research = bool(snapshot.learning.recent_patterns or snapshot.learning.optimization_suggestions)
        risk_high = snapshot.overview.liquidation_probability not in {"0.00%", "低", "--"}
        states = {
            "TraderAgent": ("RUN", top.current_task, top.current_agent == "TraderAgent"),
            "ResearchAgent": ("LEARN" if has_research else "IDLE", "分析交易样本" if has_research else "休眠", False),
            "RiskAgent": ("ALERT" if risk_high or top.ai_status == "异常" else "OK", "检查爆仓风险" if risk_high else "健康", top.current_agent == "RiskAgent"),
            "OptimizerAgent": (
                "READY" if snapshot.learning.optimization_suggestions else "IDLE",
                "等待人工批准" if snapshot.learning.optimization_suggestions else "休眠",
                False,
            ),
        }
        labels = {
            "TraderAgent": "Trader（交易员）",
            "ResearchAgent": "Research（研究员）",
            "RiskAgent": "Risk（风控官）",
            "OptimizerAgent": "Optimizer（优化员）",
        }
        for key, button in self.cards.items():
            state, status, active = states[key]
            button.setText(f"{state}  {labels[key]}\n{status}")
            button.setProperty("active", str(active).lower())
            button.style().unpolish(button)
            button.style().polish(button)
        self._details = {
            "TraderAgent": f"当前任务：{top.current_task}。建议：{snapshot.decision.get('AI建议', '--')}。",
            "ResearchAgent": "最近学习：" + self._first(snapshot.learning.recent_patterns),
            "RiskAgent": f"爆仓概率：{snapshot.overview.liquidation_probability}。连续亏损：{snapshot.overview.consecutive_losses}。",
            "OptimizerAgent": "优化建议：" + self._first(snapshot.learning.optimization_suggestions),
        }

    def show_detail(self, agent: str) -> None:
        self.detail.setText(self._details.get(agent, "暂无详情。"))

    def _first(self, items: list[str]) -> str:
        return items[0] if items else "暂无。"


class PositionCards(Panel):
    def __init__(self) -> None:
        super().__init__("持仓监控（Position）", "当前仓位")
        self._last_signature: tuple[tuple[str, ...], ...] | None = None
        self.row = QVBoxLayout()
        self.row.setContentsMargins(0, 0, 0, 0)
        self.row.setSpacing(6)
        self.layout.addLayout(self.row)

    def update_snapshot(self, snapshot: MissionControlSnapshot) -> None:
        signature = tuple(
            (
                position.symbol,
                position.direction,
                position.leverage,
                position.current_price,
                position.price_change_24h,
                position.price_updated_at,
                position.price_age,
                position.price_freshness,
                position.quantity,
                position.average_price,
                position.position_value,
                position.holding_time,
                position.margin,
                position.pnl,
                position.return_pct,
                position.stop_loss,
                position.take_profit,
                position.liquidation_price,
                position.liquidation_distance,
                position.var95,
                position.recommended_size,
                position.recommended_leverage,
                position.recommendation_reason,
                position.risk_level,
                position.risk_score,
                position.suggestion,
                position.plain_advice,
                position.data_source,
            )
            for position in snapshot.positions
        )
        if signature == self._last_signature:
            return
        self._last_signature = signature
        self._clear()
        ordered = sorted(snapshot.positions, key=lambda item: 0 if "BTC" in item.symbol else 1 if "ETH" in item.symbol else 2)
        for position in ordered[:2]:
            self.row.addWidget(self._card(position, snapshot))

    def update_positions(self, positions: list[PositionRisk]) -> None:
        self._last_signature = None
        self._clear()
        ordered = sorted(positions, key=lambda item: 0 if "BTC" in item.symbol else 1 if "ETH" in item.symbol else 2)
        for position in ordered[:2]:
            self.row.addWidget(self._card(position))

    def _clear(self) -> None:
        while self.row.count():
            item = self.row.takeAt(0)
            widget = item.widget()
            if widget:
                widget.deleteLater()

    def _card(self, position: PositionRisk, snapshot: MissionControlSnapshot | None = None) -> QWidget:
        card = QFrame()
        card.setObjectName("PositionCard")
        card.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        layout = QVBoxLayout(card)
        layout.setContentsMargins(12, 9, 12, 9)
        layout.setSpacing(7)

        header = QHBoxLayout()
        title = QLabel(position.symbol)
        title.setObjectName("CardTitle")
        header.addWidget(title)
        header.addStretch(1)
        header.addWidget(self._badge("无持仓" if not _is_active_position(position) else f"{position.direction} {position.leverage}", position.risk_level))
        layout.addLayout(header)

        pulse_items = [
            ("标记价", position.current_price),
            ("OKX日涨跌", position.price_change_24h),
            ("更新", f"{position.price_updated_at} / {position.price_age}"),
            ("数据", position.price_freshness),
        ]
        layout.addLayout(self._field_grid(pulse_items, columns=2))

        if not _is_active_position(position):
            symbol = position.symbol.split("-")[0] if position.symbol else "--"
            brief = _latest_symbol_brief(snapshot.brain_logs, symbol) if snapshot else "等待信号"
            empty = QLabel("无持仓")
            empty.setObjectName("PositionEmpty")
            layout.addWidget(empty)
            layout.addWidget(self._plain_text(position.plain_advice))
            layout.addLayout(
                self._field_grid(
                    [
                        ("最近观察", brief),
                        ("数据来源", position.data_source),
                    ],
                    columns=1,
                )
            )
            return card

        layout.addLayout(
            self._field_grid(
                [
                    ("开仓均价", position.average_price),
                    ("持仓金额", position.position_value),
                    ("浮动盈亏", position.pnl),
                    ("盈亏比例", position.return_pct),
                    ("预估强平价", position.liquidation_price),
                    ("距强平", position.liquidation_distance),
                    ("止损价/规则", position.stop_loss),
                    ("止盈价/规则", position.take_profit),
                ],
                columns=2,
                tone_labels={"浮动盈亏", "盈亏比例"},
            )
        )
        layout.addWidget(self._plain_text(position.plain_advice))
        layout.addLayout(
            self._field_grid(
                [
                    ("风险分", position.risk_score),
                    ("AI建议", position.suggestion),
                    ("数据来源", position.data_source),
                    ("说明", position.recommendation_reason),
                ],
                columns=1,
            )
        )
        return card

    def _field_grid(
        self,
        items: list[tuple[str, str]],
        *,
        columns: int = 2,
        tone_labels: set[str] | None = None,
    ) -> QGridLayout:
        tone_labels = tone_labels or set()
        grid = QGridLayout()
        grid.setHorizontalSpacing(10)
        grid.setVerticalSpacing(4)
        for index, (label, value) in enumerate(items):
            name = QLabel(label)
            name.setObjectName("FieldLabel")
            data = QLabel(value or "--")
            data.setObjectName("FieldValue")
            data.setWordWrap(True)
            if label in tone_labels:
                _apply_tone(data, _tone_for_number(value))
            row, col = divmod(index, max(1, columns))
            grid.addWidget(name, row * 2, col)
            grid.addWidget(data, row * 2 + 1, col)
        return grid

    def _plain_text(self, text: str) -> QLabel:
        label = QLabel(text or "等待更多数据。")
        label.setObjectName("PositionPlainText")
        label.setWordWrap(True)
        return label

    def _badge(self, text: str, risk_level: str) -> QLabel:
        badge = QLabel(text)
        badge.setObjectName("PositionBadge")
        if risk_level in {"危险", "高"}:
            _apply_tone(badge, "negative")
        elif risk_level == "中":
            _apply_tone(badge, "warning")
        else:
            _apply_tone(badge, "positive" if text != "无持仓" else "neutral")
        return badge


class TradingPlaybook(Panel):
    def __init__(self) -> None:
        super().__init__("AI交易剧本（Playbook）", "下一步情景")
        self.host = QWidget()
        self.host_layout = QVBoxLayout(self.host)
        self.host_layout.setContentsMargins(0, 0, 0, 0)
        self.host_layout.setSpacing(6)
        scroll = QScrollArea()
        scroll.setObjectName("PlaybookScroll")
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setWidget(self.host)
        self.layout.addWidget(scroll)
        self.cards: dict[str, QLabel] = {}
        for key, title in (
            [
                ("btc_setup", "BTC 剧本"),
                ("eth_setup", "ETH 剧本"),
                ("reject_rule", "拒绝交易"),
                ("risk_takeover", "风控接管"),
            ]
        ):
            card = QFrame()
            card.setObjectName("PlaybookCard")
            card_layout = QVBoxLayout(card)
            card_layout.setContentsMargins(10, 7, 10, 7)
            card_layout.setSpacing(4)
            title_label = QLabel(title)
            title_label.setObjectName("CardTitle")
            body = QLabel("--")
            body.setObjectName("PlaybookText")
            body.setWordWrap(True)
            card_layout.addWidget(title_label)
            card_layout.addWidget(body)
            self.cards[key] = body
            self.host_layout.addWidget(card)
        self.host_layout.addStretch(1)

    def update_snapshot(self, snapshot: MissionControlSnapshot) -> None:
        signal, _tone = _action_signal(snapshot)
        market_score = snapshot.overview.market_score
        confidence = snapshot.overview.ai_confidence
        next_action = snapshot.decision.get("预计下一动作", "--")
        risk_state = snapshot.risk_center.auto_stop_status
        btc_brief = _latest_symbol_brief(snapshot.brain_logs, "BTC")
        eth_brief = _latest_symbol_brief(snapshot.brain_logs, "ETH")

        self.cards["btc_setup"].setText(
            f"当前：{btc_brief}\n"
            f"计划：趋势评分继续抬升且风控恢复正常时，才允许进入准备开仓；否则观望。\n"
            f"动作：{signal}"
        )
        self.cards["eth_setup"].setText(
            f"当前：{eth_brief}\n"
            f"计划：只跟随高确定性趋势，不在震荡里抢方向。\n"
            f"下一步：{next_action}"
        )
        self.cards["reject_rule"].setText(
            "拒绝条件：趋势评分不足、Funding异常、连续亏损预警、API异常、信号失效或风险预算不足。\n"
            f"当前市场评分：{market_score} / AI信心：{confidence}"
        )
        self.cards["risk_takeover"].setText(
            f"当前状态：{risk_state}\n"
            f"今日剩余风险预算：{snapshot.risk_center.today_risk_budget}\n"
            f"最大允许亏损：{snapshot.risk_center.max_allowed_loss}\n"
            "风控优先级高于开仓信号。"
        )


class LearningNotes(Panel):
    def __init__(self) -> None:
        super().__init__("学习审计（Learning Audit）", "发现、建议、审批")
        self.grid = QGridLayout()
        self.grid.setSpacing(10)
        self.layout.addLayout(self.grid)
        self.boxes: dict[str, QLabel] = {}
        for index, (key, title) in enumerate(
            [
                ("recent_patterns", "最近发现"),
                ("winning_features", "盈利特征"),
                ("losing_features", "亏损特征"),
                ("recent_backtests", "最近回测"),
                ("optimization_suggestions", "优化建议"),
                ("recent_upgrades", "最近升级"),
                ("version_history", "版本历史"),
            ]
        ):
            box = QFrame()
            box.setObjectName("LearningCard")
            box.setMinimumHeight(68)
            layout = QVBoxLayout(box)
            layout.setContentsMargins(8, 6, 8, 6)
            label = QLabel(title)
            label.setObjectName("CardTitle")
            text = QLabel("--")
            text.setObjectName("SubtleText")
            text.setWordWrap(True)
            layout.addWidget(label)
            layout.addWidget(text)
            self.boxes[key] = text
            row, col = divmod(index, 2)
            self.grid.addWidget(box, row, col)

    def update_data(self, data: LearningAudit) -> None:
        for key, label in self.boxes.items():
            items = getattr(data, key)
            text = "\n".join(f"- {item}" for item in items[:3]) if items else "- 暂无"
            if key == "optimization_suggestions" and items:
                text += "\n状态：等待人工批准"
            label.setText(text)
