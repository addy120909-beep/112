from __future__ import annotations

from dash import Input, Output, State, clientside_callback, ctx, html

from trading_system.dashboard.frontend.charts import market_figure
from trading_system.dashboard.frontend.components import log_line, metric_card
from trading_system.dashboard.schemas import ControlParams


def register_callbacks(dash_app, service) -> None:
    @dash_app.callback(
        Output("snapshot-store", "data"),
        Input("refresh-interval", "n_intervals"),
    )
    def refresh_snapshot(_n):
        snapshot = service.snapshot(log_limit=80).model_dump()
        snapshot["strategy"] = service.strategy().model_dump()
        snapshot["risk"] = service.risk().model_dump()
        return snapshot

    @dash_app.callback(
        Output("account-cards", "children"),
        Input("snapshot-store", "data"),
    )
    def render_account(snapshot):
        account = (snapshot or {}).get("account", {})
        return [
            metric_card("总资产", f"{account.get('total_equity', 0):,.2f} USDT", account.get("total_equity", 0)),
            metric_card("可用保证金", f"{account.get('available_margin', 0):,.2f} USDT", account.get("available_margin", 0)),
            metric_card("浮动盈亏", f"{account.get('unrealized_pnl', 0):,.2f} USDT", account.get("unrealized_pnl", 0)),
            metric_card("今日收益", f"{account.get('today_pnl', 0):,.2f}", account.get("today_pnl", 0)),
            metric_card("累计收益", f"{account.get('cumulative_pnl', 0):,.2f}", account.get("cumulative_pnl", 0)),
        ]

    @dash_app.callback(
        Output("positions-table", "data"),
        Input("snapshot-store", "data"),
    )
    def render_positions(snapshot):
        positions = ((snapshot or {}).get("positions", {}) or {}).get("positions", [])
        rows = []
        for item in positions:
            return_pct = float(item.get("return_pct") or 0)
            rows.append(
                {
                    "symbol": item.get("symbol", ""),
                    "side": item.get("side", ""),
                    "leverage": f"{item.get('leverage', 0):.0f}x",
                    "entry_price": f"{item.get('entry_price', 0):,.2f}",
                    "current_price": f"{item.get('current_price', 0):,.2f}",
                    "return_pct": f"{return_pct * 100:.2f}%",
                    "return_raw": return_pct,
                    "stop_loss": f"{item.get('stop_loss', 0):,.2f}",
                    "take_profit": f"{item.get('take_profit', 0):,.2f}",
                }
            )
        return rows

    @dash_app.callback(
        Output("strategy-status", "children"),
        Output("recent-signals", "children"),
        Input("snapshot-store", "data"),
    )
    def render_strategy(snapshot):
        strategy = (snapshot or {}).get("strategy", {})
        status = strategy.get("status", "等待信号")
        signals = strategy.get("recent_signals", [])[-10:]
        status_node = html.Div(
            [
                html.Div(status, className=f"state-badge state-{status}"),
                html.Div(f"当前信号：{strategy.get('current_signal', '暂无')}", className="muted"),
                html.Div(f"策略版本：{strategy.get('version', 'high_risk_v1')}", className="muted"),
            ]
        )
        signal_nodes = [
            html.Div(
                [
                    html.Span(item.get("时间", ""), className="signal-time"),
                    html.Span(item.get("事件", ""), className="signal-event"),
                    html.Span(item.get("说明", ""), className="signal-reason"),
                ],
                className="signal-row",
            )
            for item in signals
        ]
        return status_node, signal_nodes or [html.Div("暂无信号", className="muted")]

    @dash_app.callback(
        Output("control-result", "children"),
        Output("snapshot-store", "data", allow_duplicate=True),
        Input("btn-start", "n_clicks"),
        Input("btn-stop", "n_clicks"),
        Input("btn-pause", "n_clicks"),
        Input("btn-resume", "n_clicks"),
        Input("btn-close", "n_clicks"),
        Input("btn-emergency", "n_clicks"),
        State("control-leverage", "value"),
        State("control-risk", "value"),
        State("control-take-profit", "value"),
        State("control-stop-loss", "value"),
        prevent_initial_call=True,
    )
    def execute_control(
        _start,
        _stop,
        _pause,
        _resume,
        _close,
        _emergency,
        leverage,
        risk,
        take_profit,
        stop_loss,
    ):
        action_by_button = {
            "btn-start": "start",
            "btn-stop": "stop",
            "btn-pause": "pause",
            "btn-resume": "resume",
            "btn-close": "close_position",
            "btn-emergency": "emergency_close_all",
        }
        action = action_by_button.get(ctx.triggered_id)
        if action is None:
            return "未识别的交易动作", service.snapshot(log_limit=80).model_dump()
        params = {
            "leverage": int(leverage or 10),
            "risk_per_trade": float(risk or 0),
            "take_profit_pct": float(take_profit or 0),
            "stop_loss_pct": float(stop_loss or 0),
        }
        result = service.execute_control(action=action, params=ControlParams(**params))
        snapshot = service.snapshot(log_limit=80).model_dump()
        snapshot["strategy"] = service.strategy().model_dump()
        snapshot["risk"] = service.risk().model_dump()
        message = f"{result.updated_at} | {result.strategy_status} | {result.last_result}"
        return message, snapshot

    @dash_app.callback(
        Output("risk-cards", "children"),
        Input("snapshot-store", "data"),
    )
    def render_risk(snapshot):
        risk = (snapshot or {}).get("risk", {})
        return [
            metric_card("今日亏损", f"{risk.get('today_loss', 0):.2f}", -abs(risk.get("today_loss", 0))),
            metric_card("连续亏损次数", str(risk.get("consecutive_losses", 0)), -risk.get("consecutive_losses", 0)),
            metric_card("最大回撤", f"{risk.get('max_drawdown', 0) * 100:.2f}%", -risk.get("max_drawdown", 0)),
            metric_card("爆仓风险估计", risk.get("liquidation_risk", "低"), 0),
        ]

    @dash_app.callback(
        Output("logs-list", "children"),
        Input("snapshot-store", "data"),
    )
    def render_logs(snapshot):
        logs = ((snapshot or {}).get("logs", {}) or {}).get("logs", [])[-80:]
        return [log_line(item) for item in logs] or [html.Div("暂无日志", className="muted")]

    @dash_app.callback(
        Output("market-chart", "figure"),
        Input("market-tabs", "value"),
        Input("refresh-interval", "n_intervals"),
    )
    def render_market(symbol, _n):
        return market_figure(symbol or "BTC")

    clientside_callback(
        """
        function(n_clicks) {
            if (!n_clicks) { return ""; }
            const el = document.documentElement;
            if (!document.fullscreenElement) {
                el.requestFullscreen && el.requestFullscreen();
            } else {
                document.exitFullscreen && document.exitFullscreen();
            }
            return "";
        }
        """,
        Output("fullscreen-button", "title"),
        Input("fullscreen-button", "n_clicks"),
        State("fullscreen-button", "title"),
        prevent_initial_call=True,
    )
