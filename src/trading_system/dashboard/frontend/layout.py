from __future__ import annotations

from dash import dcc, html

from trading_system.dashboard.frontend.components import (
    account_section,
    header,
    logs_panel,
    market_section,
    positions_table,
    risk_panel,
    strategy_panel,
    trade_panel,
)


def build_layout() -> html.Div:
    return html.Div(
        [
            dcc.Interval(id="refresh-interval", interval=1000, n_intervals=0),
            dcc.Store(id="snapshot-store"),
            header(),
            account_section(),
            html.Div(
                [
                    positions_table(),
                    html.Div([strategy_panel(), trade_panel()], className="right-stack"),
                ],
                className="main-grid",
            ),
            market_section(),
            html.Div(
                [
                    risk_panel(),
                    logs_panel(),
                ],
                className="bottom-grid",
            ),
        ],
        className="dashboard-root",
    )
