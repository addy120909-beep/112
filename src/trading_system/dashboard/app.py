from __future__ import annotations

import asyncio

from trading_system.dashboard.config import DashboardConfig
from trading_system.dashboard.control import TradingEngineController
from trading_system.dashboard.log_reader import LogReader
from trading_system.dashboard.okx_provider import OKXDashboardProvider
from trading_system.dashboard.schemas import ControlRequest
from trading_system.dashboard.service import DashboardService
from trading_system.dashboard.state_reader import RuntimeStateReader
from trading_system.execution.okx_client import load_dotenv

try:
    from fastapi import FastAPI, Query, WebSocket, WebSocketDisconnect
    from fastapi.middleware.cors import CORSMiddleware
except ImportError as exc:  # pragma: no cover
    raise RuntimeError("请先安装依赖：pip install fastapi uvicorn pydantic") from exc


def create_app(config: DashboardConfig | None = None) -> FastAPI:
    load_dotenv()
    config = config or DashboardConfig.from_env()
    service = create_service(config)
    app = FastAPI(
        title="本地量化交易控制台后端",
        version="0.1.0",
        description="提供账户、持仓、日志接口和WebSocket实时推送。",
    )
    app.state.dashboard_service = service
    app.state.dashboard_config = config
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.get("/api/health")
    async def health():
        return {"status": "ok", "service": "dashboard-backend"}

    @app.get("/api/account")
    async def account():
        return app.state.dashboard_service.account()

    @app.get("/api/positions")
    async def positions():
        return app.state.dashboard_service.positions()

    @app.get("/api/logs")
    async def logs(
        limit: int = Query(default=100, ge=1, le=500),
        level: str | None = Query(default=None),
    ):
        return app.state.dashboard_service.logs(limit=limit, level=level)

    @app.get("/api/strategy")
    async def strategy():
        return app.state.dashboard_service.strategy()

    @app.get("/api/risk")
    async def risk():
        return app.state.dashboard_service.risk()

    @app.get("/api/control")
    async def control_state():
        return app.state.dashboard_service.control_state()

    @app.post("/api/control")
    async def control(request: ControlRequest):
        return app.state.dashboard_service.execute_control(
            action=request.action,
            params=request.params,
        )

    @app.websocket("/ws/status")
    async def ws_status(websocket: WebSocket):
        await websocket.accept()
        try:
            while True:
                snapshot = app.state.dashboard_service.snapshot(log_limit=50)
                await websocket.send_json(snapshot.model_dump())
                await asyncio.sleep(config.ws_push_interval_seconds)
        except WebSocketDisconnect:
            return

    try:
        from trading_system.dashboard.frontend.app import mount_dash_app

        mount_dash_app(app)
    except ImportError:
        pass

    return app


def create_service(config: DashboardConfig) -> DashboardService:
    state_reader = RuntimeStateReader(config.runtime_state_path)
    provider = OKXDashboardProvider(
        state_reader=state_reader,
        simulated_trading=config.simulated_trading,
    )
    log_reader = LogReader(config.logs_dir)
    controller = TradingEngineController(
        state_path=config.control_state_path,
        logs_dir=config.logs_dir,
        simulated_trading=config.simulated_trading,
    )
    return DashboardService(provider=provider, log_reader=log_reader, controller=controller)


app = create_app()
