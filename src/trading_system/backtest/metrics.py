from __future__ import annotations

import math

import pandas as pd

from trading_system.backtest.models import Trade


def max_drawdown(equity: pd.Series) -> float:
    peaks = equity.cummax()
    drawdowns = equity / peaks - 1.0
    return abs(float(drawdowns.min())) if len(drawdowns) else 0.0


def profit_factor(trades: list[Trade]) -> float:
    gains = sum(trade.net_pnl for trade in trades if trade.net_pnl > 0)
    losses = abs(sum(trade.net_pnl for trade in trades if trade.net_pnl < 0))
    if losses == 0:
        return math.inf if gains > 0 else 0.0
    return gains / losses


def summarize_performance(
    initial_equity: float,
    final_equity: float,
    equity_curve: pd.DataFrame,
    trades: list[Trade],
) -> dict[str, float]:
    returns = equity_curve["equity"].pct_change().dropna()
    downside = returns[returns < 0]
    win_count = sum(1 for trade in trades if trade.is_win)
    total_trades = len(trades)
    sharpe = 0.0
    if returns.std(ddof=0) > 0:
        sharpe = float(returns.mean() / returns.std(ddof=0))

    sortino = 0.0
    if len(downside) and downside.std(ddof=0) > 0:
        sortino = float(returns.mean() / downside.std(ddof=0))

    return {
        "total_return": final_equity / initial_equity - 1.0,
        "net_pnl": final_equity - initial_equity,
        "max_drawdown": max_drawdown(equity_curve["equity"]),
        "trade_count": float(total_trades),
        "win_rate": win_count / total_trades if total_trades else 0.0,
        "profit_factor": profit_factor(trades),
        "avg_trade_pnl": sum(trade.net_pnl for trade in trades) / total_trades
        if total_trades
        else 0.0,
        "sharpe_per_bar": sharpe,
        "sortino_per_bar": sortino,
    }

