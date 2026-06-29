from __future__ import annotations

from trading_system.mission_control.app import main as run


def create_application(*_args, **_kwargs):
    raise RuntimeError("Legacy desktop terminal has been removed. Use Mission Control.")
