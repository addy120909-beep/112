from __future__ import annotations

from typing import Any

from dash import dash_table, dcc, html

from trading_system.dashboard.frontend.theme import CARD_STYLE, pnl_class


def metric_card(title: str, value: str, change: float = 0.0) -> html.Div:
    return html.Div(
        [
            html.Div(title, className="metric-title"),
            html.Div(value, className=f"metric-value {pnl_class(change)}"),
        ],
        className="metric-card",
    )


def header() -> html.Div:
    return html.Div(
        [
            html.Div(
                [
                    html.Div("OKX BTC/ETH 高风险趋势交易控制台", className="app-title"),
                    html.Div("TradingView 风格 · 本地控制台 · 1秒刷新", className="app-subtitle"),
                ]
            ),
            html.Div(
                [
                    html.Span("模拟盘", className="status-pill info"),
                    html.Span("WebSocket/API", className="status-pill ok"),
                    html.Button("全屏", id="fullscreen-button", className="icon-button"),
                ],
                className="header-actions",
            ),
        ],
        className="topbar",
    )


def account_section() -> html.Div:
    return html.Div(id="account-cards", className="account-grid")


def positions_table() -> html.Div:
    return html.Div(
        [
            section_title("持仓区域"),
            dash_table.DataTable(
                id="positions-table",
                columns=[
                    {"name": "币种", "id": "symbol"},
                    {"name": "方向", "id": "side"},
                    {"name": "杠杆", "id": "leverage"},
                    {"name": "开仓价", "id": "entry_price"},
                    {"name": "当前价", "id": "current_price"},
                    {"name": "收益率", "id": "return_pct"},
                    {"name": "止损价", "id": "stop_loss"},
                    {"name": "止盈价", "id": "take_profit"},
                ],
                data=[],
                style_as_list_view=True,
                style_cell={
                    "backgroundColor": "#111827",
                    "color": "#e5e7eb",
                    "border": "1px solid #1f2937",
                    "fontFamily": "Inter, Segoe UI, Arial",
                    "fontSize": "13px",
                    "padding": "8px",
                },
                style_header={
                    "backgroundColor": "#020617",
                    "fontWeight": "600",
                    "color": "#9ca3af",
                },
                style_data_conditional=[
                    {
                        "if": {"filter_query": "{return_raw} > 0", "column_id": "return_pct"},
                        "color": "#22c55e",
                    },
                    {
                        "if": {"filter_query": "{return_raw} < 0", "column_id": "return_pct"},
                        "color": "#ef4444",
                    },
                ],
            ),
        ],
        style=CARD_STYLE,
        className="panel",
    )


def strategy_panel() -> html.Div:
    return html.Div(
        [
            section_title("策略区域"),
            html.Div(id="strategy-status", className="strategy-status"),
            html.Div("最近10次交易信号", className="subsection-title"),
            html.Div(id="recent-signals", className="signals-list"),
        ],
        style=CARD_STYLE,
        className="panel",
    )


def trade_panel() -> html.Div:
    return html.Div(
        [
            section_title("交易面板"),
            html.Div(
                [
                    control_input("杠杆倍数", "control-leverage", 10, 1),
                    control_input("单笔风险", "control-risk", 0.01, 0.001),
                    control_input("止盈比例", "control-take-profit", 0.007, 0.001),
                    control_input("止损比例", "control-stop-loss", 0.0035, 0.001),
                ],
                className="control-input-grid",
            ),
            html.Div(
                [
                    html.Button("启动策略", id="btn-start", className="trade-button ok"),
                    html.Button("停止策略", id="btn-stop", className="trade-button danger"),
                    html.Button("暂停", id="btn-pause", className="trade-button warn"),
                    html.Button("恢复", id="btn-resume", className="trade-button info"),
                    html.Button("平仓", id="btn-close", className="trade-button"),
                    html.Button("紧急全部平仓", id="btn-emergency", className="trade-button emergency"),
                ],
                className="trade-button-grid",
            ),
            html.Div(id="control-result", className="control-result"),
        ],
        style=CARD_STYLE,
        className="panel",
    )


def control_input(label: str, input_id: str, value: float, step: float) -> html.Div:
    return html.Div(
        [
            html.Label(label, className="control-label"),
            dcc.Input(
                id=input_id,
                type="number",
                value=value,
                step=step,
                className="control-input",
            ),
        ],
        className="control-field",
    )


def market_section() -> html.Div:
    return html.Div(
        [
            section_title("行情区域"),
            dcc.Tabs(
                id="market-tabs",
                value="BTC",
                children=[
                    dcc.Tab(label="BTC", value="BTC", className="tab", selected_className="tab-selected"),
                    dcc.Tab(label="ETH", value="ETH", className="tab", selected_className="tab-selected"),
                ],
                className="tabs",
            ),
            dcc.Graph(id="market-chart", config={"displayModeBar": True, "responsive": True}),
        ],
        style=CARD_STYLE,
        className="market-panel",
    )


def risk_panel() -> html.Div:
    return html.Div(
        [
            section_title("风险区域"),
            html.Div(id="risk-cards", className="risk-grid"),
        ],
        style=CARD_STYLE,
        className="panel",
    )


def logs_panel() -> html.Div:
    return html.Div(
        [
            section_title("日志区域"),
            html.Div(id="logs-list", className="logs-list"),
        ],
        style=CARD_STYLE,
        className="logs-panel",
    )


def section_title(text: str) -> html.Div:
    return html.Div(text, className="section-title")


def log_line(item: dict[str, Any]) -> html.Div:
    level = item.get("level", "info")
    return html.Div(
        [
            html.Span(item.get("timestamp", ""), className="log-time"),
            html.Span(item.get("event", ""), className=f"log-event {level}"),
            html.Span(item.get("message", "") or item.get("event", ""), className="log-message"),
        ],
        className="log-line",
    )
