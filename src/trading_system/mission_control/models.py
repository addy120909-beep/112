from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class TopStatus:
    ai_status: str = "异常"
    current_agent: str = "ManagerAgent"
    current_task: str = "等待信号"
    uptime: str = "--"
    cpu: str = "--"
    memory: str = "--"
    threads: str = "--"
    websocket: str = "--"
    api_status: str = "--"


@dataclass(frozen=True)
class OverviewMetrics:
    ai_confidence: str = "--"
    market_score: str = "--"
    total_equity: str = "--"
    today_pnl: str = "--"
    cumulative_pnl: str = "--"
    max_drawdown: str = "--"
    liquidation_probability: str = "--"
    consecutive_losses: str = "--"


@dataclass(frozen=True)
class AccountCenterMetrics:
    total_equity: str = "--"
    today_pnl: str = "--"
    cumulative_pnl: str = "--"
    max_drawdown: str = "--"
    sharpe: str = "--"
    calmar: str = "--"
    sortino: str = "--"
    win_rate: str = "--"
    profit_loss_ratio: str = "--"
    fee_ratio: str = "--"
    funding_fee_ratio: str = "--"


@dataclass(frozen=True)
class RiskCenterMetrics:
    var95: str = "--"
    cvar95: str = "--"
    liquidation_probability: str = "--"
    recommended_leverage: str = "--"
    recommended_position: str = "--"
    consecutive_losses: str = "--"
    max_allowed_loss: str = "--"
    today_risk_budget: str = "--"
    auto_stop_status: str = "--"


@dataclass(frozen=True)
class ExceptionCenterMetrics:
    api_exceptions: str = "--"
    websocket_exceptions: str = "--"
    thread_exceptions: str = "--"
    trade_exceptions: str = "--"
    risk_exceptions: str = "--"
    reconnect_records: str = "--"


@dataclass(frozen=True)
class BrainLog:
    timestamp: str
    agent: str
    title: str
    detail: str = ""
    category: str = "运行"


@dataclass(frozen=True)
class PositionRisk:
    symbol: str = "--"
    direction: str = "--"
    leverage: str = "--"
    current_price: str = "--"
    price_change_24h: str = "--"
    price_updated_at: str = "--"
    price_age: str = "--"
    price_freshness: str = "--"
    quantity: str = "--"
    average_price: str = "--"
    position_value: str = "--"
    holding_time: str = "--"
    margin: str = "--"
    pnl: str = "--"
    return_pct: str = "--"
    stop_loss: str = "--"
    take_profit: str = "--"
    liquidation_price: str = "--"
    liquidation_distance: str = "--"
    var95: str = "--"
    recommended_size: str = "--"
    recommended_leverage: str = "--"
    recommendation_reason: str = "--"
    risk_level: str = "--"
    risk_score: str = "--"
    suggestion: str = "--"
    plain_advice: str = "--"
    data_source: str = "--"


@dataclass(frozen=True)
class LearningAudit:
    recent_patterns: list[str] = field(default_factory=list)
    winning_features: list[str] = field(default_factory=list)
    losing_features: list[str] = field(default_factory=list)
    recent_backtests: list[str] = field(default_factory=list)
    optimization_suggestions: list[str] = field(default_factory=list)
    recent_upgrades: list[str] = field(default_factory=list)
    version_history: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class MissionControlSnapshot:
    top_status: TopStatus = field(default_factory=TopStatus)
    overview: OverviewMetrics = field(default_factory=OverviewMetrics)
    account_center: AccountCenterMetrics = field(default_factory=AccountCenterMetrics)
    risk_center: RiskCenterMetrics = field(default_factory=RiskCenterMetrics)
    exception_center: ExceptionCenterMetrics = field(default_factory=ExceptionCenterMetrics)
    decision: dict[str, str] = field(default_factory=dict)
    brain_logs: list[BrainLog] = field(default_factory=list)
    positions: list[PositionRisk] = field(default_factory=list)
    learning: LearningAudit = field(default_factory=LearningAudit)
    refreshed_at: str = "--"
