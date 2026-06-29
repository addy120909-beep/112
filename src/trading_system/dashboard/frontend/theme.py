CARD_STYLE = {
    "background": "#111827",
    "border": "1px solid #1f2937",
    "borderRadius": "8px",
    "padding": "12px",
    "boxShadow": "0 10px 30px rgba(0,0,0,0.22)",
}

PLOT_TEMPLATE = {
    "layout": {
        "paper_bgcolor": "#0b1120",
        "plot_bgcolor": "#0b1120",
        "font": {"color": "#d1d5db"},
        "xaxis": {
            "gridcolor": "#1f2937",
            "zerolinecolor": "#1f2937",
            "rangeslider": {"visible": False},
        },
        "yaxis": {"gridcolor": "#1f2937", "zerolinecolor": "#1f2937"},
        "margin": {"l": 45, "r": 20, "t": 30, "b": 35},
    }
}


def pnl_class(value: float) -> str:
    if value > 0:
        return "positive"
    if value < 0:
        return "negative"
    return "neutral"
