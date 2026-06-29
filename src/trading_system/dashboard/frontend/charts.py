from __future__ import annotations

import plotly.graph_objects as go
from plotly.subplots import make_subplots

from trading_system.dashboard.frontend.data import load_market, load_runtime_state
from trading_system.dashboard.frontend.theme import PLOT_TEMPLATE


def market_figure(symbol: str) -> go.Figure:
    data = load_market(symbol)
    fig = make_subplots(
        rows=3,
        cols=1,
        shared_xaxes=True,
        vertical_spacing=0.03,
        row_heights=[0.62, 0.19, 0.19],
    )
    if data.empty:
        fig.update_layout(**PLOT_TEMPLATE["layout"], height=620)
        return fig

    fig.add_trace(
        go.Candlestick(
            x=data["datetime"],
            open=data["open"],
            high=data["high"],
            low=data["low"],
            close=data["close"],
            increasing_line_color="#22c55e",
            decreasing_line_color="#ef4444",
            name=f"{symbol} K线",
        ),
        row=1,
        col=1,
    )
    fig.add_trace(
        go.Scatter(x=data["datetime"], y=data["ema20"], line={"color": "#facc15", "width": 1.2}, name="EMA20"),
        row=1,
        col=1,
    )
    fig.add_trace(
        go.Scatter(x=data["datetime"], y=data["ema60"], line={"color": "#38bdf8", "width": 1.2}, name="EMA60"),
        row=1,
        col=1,
    )
    fig.add_trace(
        go.Scatter(x=data["datetime"], y=data["rsi"], line={"color": "#a78bfa", "width": 1.2}, name="RSI"),
        row=2,
        col=1,
    )
    fig.add_hline(y=70, line_color="#ef4444", line_width=0.8, row=2, col=1)
    fig.add_hline(y=30, line_color="#22c55e", line_width=0.8, row=2, col=1)
    fig.add_trace(
        go.Scatter(x=data["datetime"], y=data["atr"], line={"color": "#fb923c", "width": 1.2}, name="ATR"),
        row=3,
        col=1,
    )

    runtime = load_runtime_state()
    if runtime.get("symbol", "").startswith(symbol):
        for key, label, color in [
            ("entry_price", "开仓价", "#e5e7eb"),
            ("stop_price", "止损价", "#ef4444"),
            ("take_profit_price", "止盈价", "#22c55e"),
        ]:
            value = float(runtime.get(key) or 0)
            if value > 0:
                fig.add_hline(y=value, line_dash="dot", line_color=color, annotation_text=label, row=1, col=1)

    fig.update_layout(
        **PLOT_TEMPLATE["layout"],
        height=640,
        showlegend=True,
        legend={"orientation": "h", "y": 1.02, "x": 0},
    )
    fig.update_xaxes(rangeslider_visible=False)
    return fig

