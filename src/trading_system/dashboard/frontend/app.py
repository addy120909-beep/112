from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI


def mount_dash_app(fastapi_app: FastAPI) -> None:
    from dash import Dash
    from starlette.middleware.wsgi import WSGIMiddleware

    from trading_system.dashboard.frontend.callbacks import register_callbacks
    from trading_system.dashboard.frontend.layout import build_layout

    service = fastapi_app.state.dashboard_service
    dash_app = Dash(
        __name__,
        requests_pathname_prefix="/dashboard/",
        routes_pathname_prefix="/",
        assets_folder=str(Path(__file__).resolve().parent / "assets"),
        title="OKX交易控制台",
        suppress_callback_exceptions=True,
    )
    dash_app.layout = build_layout()
    register_callbacks(dash_app, service)
    fastapi_app.mount("/dashboard", WSGIMiddleware(dash_app.server))
