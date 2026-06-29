from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class ResearchTrade:
    trade_id: str
    opened_at: str
    closed_at: str
    symbol: str
    direction: str
    leverage: float
    margin: float
    entry_price: float
    exit_price: float
    fees: float
    funding_fee: float
    holding_seconds: float
    max_unrealized_profit: float
    max_unrealized_loss: float
    final_pnl: float
    return_pct: float
    is_profitable: int
    close_reason: str
    trade_source: str
    order_ids: str
    raw_json: str
