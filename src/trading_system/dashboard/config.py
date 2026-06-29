from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


ROOT_DIR = Path(__file__).resolve().parents[3]


@dataclass(frozen=True)
class DashboardConfig:
    root_dir: Path = ROOT_DIR
    logs_dir: Path = ROOT_DIR / "logs" / "okx_execution_verifier"
    runtime_state_path: Path = ROOT_DIR / "runtime" / "okx_execution_verifier" / "state.json"
    control_state_path: Path = ROOT_DIR / "runtime" / "dashboard" / "control_state.json"
    ws_push_interval_seconds: float = 1.0
    default_symbol: str = "BTC/USDT:USDT"
    simulated_trading: bool = True

    @classmethod
    def from_env(cls) -> "DashboardConfig":
        root = Path(os.getenv("TRADING_SYSTEM_ROOT", str(ROOT_DIR)))
        return cls(
            root_dir=root,
            logs_dir=Path(
                os.getenv(
                    "DASHBOARD_LOGS_DIR",
                    str(root / "logs" / "okx_execution_verifier"),
                )
            ),
            runtime_state_path=Path(
                os.getenv(
                    "DASHBOARD_STATE_PATH",
                    str(root / "runtime" / "okx_execution_verifier" / "state.json"),
                )
            ),
            control_state_path=Path(
                os.getenv(
                    "DASHBOARD_CONTROL_STATE_PATH",
                    str(root / "runtime" / "dashboard" / "control_state.json"),
                )
            ),
            ws_push_interval_seconds=float(os.getenv("DASHBOARD_WS_INTERVAL", "1")),
            default_symbol=os.getenv("DASHBOARD_DEFAULT_SYMBOL", "BTC/USDT:USDT"),
            simulated_trading=os.getenv("OKX_SIMULATED_TRADING", "1").strip() != "0",
        )
