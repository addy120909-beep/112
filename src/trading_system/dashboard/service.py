from __future__ import annotations

from trading_system.dashboard.log_reader import LogReader
from trading_system.dashboard.okx_provider import OKXDashboardProvider
from trading_system.dashboard.control import TradingControlParams, TradingEngineController
from trading_system.dashboard.schemas import (
    ControlParams,
    ControlResponse,
    DashboardSnapshot,
    RiskSnapshot,
    StrategySnapshot,
)
from trading_system.dashboard.time_utils import utc_now


class DashboardService:
    def __init__(
        self,
        provider: OKXDashboardProvider,
        log_reader: LogReader,
        controller: TradingEngineController | None = None,
    ) -> None:
        self.provider = provider
        self.log_reader = log_reader
        self.controller = controller

    def account(self):
        return self.provider.get_account()

    def positions(self):
        return self.provider.get_positions()

    def logs(self, limit: int = 100, level: str | None = None):
        return self.log_reader.read_recent(limit=limit, level=level)

    def snapshot(self, log_limit: int = 50) -> DashboardSnapshot:
        return DashboardSnapshot(
            timestamp=utc_now(),
            account=self.account(),
            positions=self.positions(),
            logs=self.logs(limit=log_limit),
        )

    def strategy(self) -> StrategySnapshot:
        logs = self.logs(limit=10)
        recent = [
            {
                "时间": item.timestamp,
                "事件": item.event,
                "说明": item.message or item.event,
            }
            for item in logs.logs[-10:]
        ]
        positions = self.positions()
        status = "持仓中" if positions.positions else "等待信号"
        if self.controller is not None:
            control_state = self.controller.get_state()
            if control_state.strategy_status in ("暂停", "停止", "紧急平仓", "平仓中"):
                status = control_state.strategy_status
        return StrategySnapshot(status=status, recent_signals=recent)

    def risk(self) -> RiskSnapshot:
        positions = self.positions()
        liquidation_risk = "低"
        for position in positions.positions:
            if position.current_price and position.liquidation_price:
                distance = abs(position.current_price - position.liquidation_price) / position.current_price
                if distance < 0.015:
                    liquidation_risk = "高"
                elif distance < 0.03:
                    liquidation_risk = "中"
        return RiskSnapshot(liquidation_risk=liquidation_risk)

    def control_state(self) -> ControlResponse:
        if self.controller is None:
            return ControlResponse(
                status="error",
                strategy_status="不可用",
                params=ControlParams(),
                last_action="",
                last_result="交易控制器未初始化",
                updated_at=utc_now(),
            )
        state = self.controller.get_state()
        return ControlResponse(
            status="ok",
            strategy_status=state.strategy_status,
            params=ControlParams(**state.params.__dict__),
            last_action=state.last_action,
            last_result=state.last_result,
            updated_at=state.updated_at,
        )

    def execute_control(self, action: str, params: ControlParams) -> ControlResponse:
        if self.controller is None:
            return self.control_state()
        state = self.controller.execute(
            action=action,  # type: ignore[arg-type]
            params=TradingControlParams(**params.model_dump()),
        )
        return ControlResponse(
            status="ok",
            strategy_status=state.strategy_status,
            params=ControlParams(**state.params.__dict__),
            last_action=state.last_action,
            last_result=state.last_result,
            updated_at=state.updated_at,
        )
