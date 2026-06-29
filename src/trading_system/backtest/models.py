from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal

import pandas as pd

Side = Literal["long", "short"]
Action = Literal["hold", "enter_long", "enter_short", "exit"]


@dataclass(frozen=True)
class Signal:
    action: Action = "hold"
    reason: str = ""
    stop_loss: float | None = None
    take_profit: float | None = None
    risk_fraction: float | None = None
    leverage: float | None = None
    metadata: dict[str, Any] = field(default_factory=dict)


@dataclass
class Position:
    symbol: str
    side: Side
    qty: float
    entry_price: float
    leverage: float
    entry_time: pd.Timestamp
    stop_loss: float | None = None
    take_profit: float | None = None
    entry_fee: float = 0.0
    funding_pnl: float = 0.0
    additions: int = 0

    @property
    def direction(self) -> int:
        return 1 if self.side == "long" else -1

    @property
    def notional(self) -> float:
        return abs(self.qty * self.entry_price)

    @property
    def initial_margin(self) -> float:
        return self.notional / self.leverage

    def unrealized_pnl(self, mark_price: float) -> float:
        return self.direction * self.qty * (mark_price - self.entry_price)


@dataclass(frozen=True)
class Trade:
    symbol: str
    side: Side
    entry_time: pd.Timestamp
    exit_time: pd.Timestamp
    entry_price: float
    exit_price: float
    qty: float
    leverage: float
    gross_pnl: float
    entry_fee: float
    exit_fee: float
    fees: float
    funding_pnl: float
    net_pnl: float
    return_pct_on_margin: float
    reason: str
    bars_held: int

    @property
    def is_win(self) -> bool:
        return self.net_pnl > 0


@dataclass(frozen=True)
class BacktestResult:
    symbol: str
    initial_equity: float
    final_equity: float
    trades: list[Trade]
    equity_curve: pd.DataFrame
    metrics: dict[str, float]
    parameters: dict[str, Any] = field(default_factory=dict)
