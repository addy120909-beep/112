from __future__ import annotations

from typing import Any, Literal

from pydantic import BaseModel, Field


class AccountSnapshot(BaseModel):
    status: Literal["ok", "not_configured", "error"]
    total_equity: float = 0.0
    available_margin: float = 0.0
    unrealized_pnl: float = 0.0
    today_pnl: float = 0.0
    cumulative_pnl: float = 0.0
    currency: str = "USDT"
    updated_at: str
    message: str = ""


class PositionSnapshot(BaseModel):
    symbol: str
    side: str
    leverage: float = 0.0
    entry_price: float = 0.0
    current_price: float = 0.0
    return_pct: float = 0.0
    stop_loss: float = 0.0
    take_profit: float = 0.0
    unrealized_pnl: float = 0.0
    liquidation_price: float = 0.0
    updated_at: str


class PositionsResponse(BaseModel):
    status: Literal["ok", "not_configured", "error"]
    positions: list[PositionSnapshot] = Field(default_factory=list)
    updated_at: str
    message: str = ""


class LogEntry(BaseModel):
    timestamp: str
    level: str
    event: str
    message: str = ""
    payload: dict[str, Any] = Field(default_factory=dict)


class LogsResponse(BaseModel):
    status: Literal["ok", "error"]
    logs: list[LogEntry] = Field(default_factory=list)
    count: int = 0
    updated_at: str
    message: str = ""


class DashboardSnapshot(BaseModel):
    timestamp: str
    account: AccountSnapshot
    positions: PositionsResponse
    logs: LogsResponse


class StrategySnapshot(BaseModel):
    status: str = "等待信号"
    current_signal: str = "暂无"
    version: str = "high_risk_v1"
    recent_signals: list[dict[str, Any]] = Field(default_factory=list)


class RiskSnapshot(BaseModel):
    today_loss: float = 0.0
    consecutive_losses: int = 0
    max_drawdown: float = 0.0
    liquidation_risk: str = "低"


class MarketSnapshot(BaseModel):
    symbol: str
    candles: list[dict[str, Any]] = Field(default_factory=list)
    ema20: list[float | None] = Field(default_factory=list)
    ema60: list[float | None] = Field(default_factory=list)
    rsi: list[float | None] = Field(default_factory=list)
    atr: list[float | None] = Field(default_factory=list)


class ControlParams(BaseModel):
    leverage: int = Field(default=10, ge=1, le=125)
    risk_per_trade: float = Field(default=0.01, ge=0.0, le=1.0)
    take_profit_pct: float = Field(default=0.007, ge=0.0, le=1.0)
    stop_loss_pct: float = Field(default=0.0035, ge=0.0, le=1.0)


class ControlRequest(BaseModel):
    action: str
    params: ControlParams


class ControlResponse(BaseModel):
    status: str
    strategy_status: str
    params: ControlParams
    last_action: str
    last_result: str
    updated_at: str
