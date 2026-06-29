from __future__ import annotations

import argparse
import json
import os
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from trading_system.execution.okx_client import OKXAPIError, OKXAuth, OKXClient, OKXClientConfig, load_dotenv


RUN_NAME = "OKX_DEMO_24H_PAPER_TRADING_TEST"
STATE_PATH = ROOT / "runtime" / "okx_demo_24h_paper_trading_state.json"
REPORT_DIR = ROOT / "reports" / "okx_demo_24h"


def _now() -> str:
    return datetime.now().isoformat(timespec="seconds")


def _redacted_present(value: str | None) -> bool:
    return bool((value or "").strip())


def _load_credentials() -> tuple[OKXAuth, str]:
    load_dotenv(ROOT / ".env")
    demo_key = os.getenv("OKX_DEMO_API_KEY", "").strip()
    demo_secret = os.getenv("OKX_DEMO_SECRET_KEY", "").strip()
    demo_passphrase = os.getenv("OKX_DEMO_PASSPHRASE", "").strip()
    if demo_key and demo_secret and demo_passphrase:
        return OKXAuth(demo_key, demo_secret, demo_passphrase), "OKX_DEMO_*"

    legacy_key = os.getenv("OKX_API_KEY", "").strip()
    legacy_secret = os.getenv("OKX_SECRET_KEY", "").strip()
    legacy_passphrase = os.getenv("OKX_PASSPHRASE", "").strip()
    if legacy_key and legacy_secret and legacy_passphrase:
        return OKXAuth(legacy_key, legacy_secret, legacy_passphrase), "OKX_API_* mapped demo-only by explicit user confirmation"

    missing = [
        name
        for name, value in {
            "OKX_DEMO_API_KEY": demo_key,
            "OKX_DEMO_SECRET_KEY": demo_secret,
            "OKX_DEMO_PASSPHRASE": demo_passphrase,
            "OKX_API_KEY": legacy_key,
            "OKX_SECRET_KEY": legacy_secret,
            "OKX_PASSPHRASE": legacy_passphrase,
        }.items()
        if not value
    ]
    raise RuntimeError(f"Missing OKX demo credentials. Missing candidates: {', '.join(missing)}")


def _normalize_position_mode(raw_mode: str | None) -> str:
    mode = (raw_mode or "").strip().lower()
    if mode in {"long_short", "long_short_mode"}:
        return "long_short"
    return "net"


def _build_child_env(auth: OKXAuth, position_mode: str) -> dict[str, str]:
    env = os.environ.copy()
    env.update(
        {
            "PYTHONPATH": str(SRC),
            "OKX_API_KEY": auth.api_key,
            "OKX_SECRET_KEY": auth.secret_key,
            "OKX_PASSPHRASE": auth.passphrase,
            "OKX_DEMO_API_KEY": auth.api_key,
            "OKX_DEMO_SECRET_KEY": auth.secret_key,
            "OKX_DEMO_PASSPHRASE": auth.passphrase,
            "OKX_SIMULATED_TRADING": "1",
            "OKX_DEMO_TRADING": "1",
            "OKX_DEMO_ONLY": "1",
            "OKX_REAL_TRADING_DISABLED": "1",
            "OKX_LIVE_TRADING_DISABLED": "1",
            "OKX_DEMO_ALLOW_ORDER_PLACEMENT": "1",
            "OKX_POSITION_MODE": position_mode,
            "MISSION_CONTROL_MODE": "okx_demo_24h",
            "MISSION_CONTROL_READ_ONLY_UI": "1",
            "MISSION_CONTROL_ENABLE_V4_LIVE_WS": "1",
            "MISSION_CONTROL_AUDIT_ONLY_UI": "1",
            "MISSION_CONTROL_DISABLE_REAL_EXECUTION": "1",
        }
    )
    env.pop("OKX_PRODUCTION_CONFIRM", None)
    return env


def _gate_check(auth: OKXAuth, credential_source: str) -> dict[str, Any]:
    unsafe = []
    if os.getenv("OKX_PRODUCTION_CONFIRM", "").strip().upper() == "YES":
        unsafe.append("OKX_PRODUCTION_CONFIRM=YES")
    if os.getenv("OKX_SIMULATED_TRADING", "1").strip() == "0":
        unsafe.append("OKX_SIMULATED_TRADING=0")
    if unsafe:
        raise RuntimeError(f"Refusing OKX demo 24H start due to unsafe env: {', '.join(unsafe)}")

    client = OKXClient(
        auth=auth,
        config=OKXClientConfig(
            base_url=os.getenv("OKX_DEMO_BASE_URL", os.getenv("OKX_BASE_URL", "https://www.okx.com")).rstrip("/"),
            simulated_trading=True,
            timeout=10.0,
            max_retries=1,
            retry_delay_seconds=0.5,
        ),
    )
    balance = client.get_balance("USDT")
    account_config = client.get_account_config()
    config_row = ((account_config.get("data") or [{}])[0]) or {}
    raw_position_mode = str(config_row.get("posMode") or "")
    position_mode = _normalize_position_mode(raw_position_mode)
    return {
        "checked_at": _now(),
        "credential_source": credential_source,
        "demo_credentials_present": {
            "OKX_DEMO_API_KEY": _redacted_present(os.getenv("OKX_DEMO_API_KEY")),
            "OKX_DEMO_SECRET_KEY": _redacted_present(os.getenv("OKX_DEMO_SECRET_KEY")),
            "OKX_DEMO_PASSPHRASE": _redacted_present(os.getenv("OKX_DEMO_PASSPHRASE")),
        },
        "legacy_credentials_present": {
            "OKX_API_KEY": _redacted_present(os.getenv("OKX_API_KEY")),
            "OKX_SECRET_KEY": _redacted_present(os.getenv("OKX_SECRET_KEY")),
            "OKX_PASSPHRASE": _redacted_present(os.getenv("OKX_PASSPHRASE")),
        },
        "forced_headers": {"x-simulated-trading": "1"},
        "forced_env": {
            "OKX_SIMULATED_TRADING": "1",
            "OKX_DEMO_TRADING": "1",
            "OKX_DEMO_ONLY": "1",
            "OKX_REAL_TRADING_DISABLED": "1",
            "OKX_LIVE_TRADING_DISABLED": "1",
            "OKX_DEMO_ALLOW_ORDER_PLACEMENT": "1",
            "OKX_POSITION_MODE": position_mode,
            "MISSION_CONTROL_MODE": "okx_demo_24h",
            "MISSION_CONTROL_READ_ONLY_UI": "1",
            "MISSION_CONTROL_ENABLE_V4_LIVE_WS": "1",
            "MISSION_CONTROL_AUDIT_ONLY_UI": "1",
            "MISSION_CONTROL_DISABLE_REAL_EXECUTION": "1",
        },
        "read_only_account_check": {
            "endpoint": "/api/v5/account/balance",
            "result_code": str(balance.get("code", "")),
            "data_rows": len(balance.get("data") or []),
        },
        "read_only_account_config_check": {
            "endpoint": "/api/v5/account/config",
            "result_code": str(account_config.get("code", "")),
            "raw_pos_mode": raw_position_mode,
            "normalized_position_mode": position_mode,
        },
    }


def _write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def _start_child(args: argparse.Namespace, env: dict[str, str], gate: dict[str, Any]) -> dict[str, Any]:
    stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    stdout_path = REPORT_DIR / f"okx_demo_24h_{stamp}.stdout.log"
    stderr_path = REPORT_DIR / f"okx_demo_24h_{stamp}.stderr.log"
    child_cmd = [
        sys.executable,
        "-B",
        str(ROOT / "scripts" / "run_okx_demo_autotrader_3d.py"),
        "--duration-seconds",
        str(args.duration_seconds),
        "--poll-seconds",
        str(args.poll_seconds),
        "--strategy-profile",
        args.strategy_profile,
    ]
    creationflags = 0
    if os.name == "nt":
        creationflags = getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0) | getattr(subprocess, "CREATE_NO_WINDOW", 0)
    stdout_file = stdout_path.open("w", encoding="utf-8")
    stderr_file = stderr_path.open("w", encoding="utf-8")
    process = subprocess.Popen(
        child_cmd,
        cwd=str(ROOT),
        env=env,
        stdout=stdout_file,
        stderr=stderr_file,
        stdin=subprocess.DEVNULL,
        creationflags=creationflags,
    )
    time.sleep(args.startup_probe_seconds)
    return_code = process.poll()
    state = {
        "run_name": RUN_NAME,
        "status": "running" if return_code is None else "exited_during_startup",
        "started_at": _now(),
        "duration_seconds": args.duration_seconds,
        "poll_seconds": args.poll_seconds,
        "strategy_profile": args.strategy_profile,
        "pid": process.pid,
        "return_code": return_code,
        "cwd": str(ROOT),
        "command": [
            sys.executable,
            "-B",
            "scripts/run_okx_demo_autotrader_3d.py",
            "--duration-seconds",
            str(args.duration_seconds),
            "--poll-seconds",
            str(args.poll_seconds),
            "--strategy-profile",
            args.strategy_profile,
        ],
        "stdout_log": str(stdout_path),
        "stderr_log": str(stderr_path),
        "safety": {
            "okx_demo_only": True,
            "okx_simulated_trading": True,
            "x_simulated_trading_header_required": True,
            "real_trading_disabled": True,
            "live_execution": False,
            "approved_for_live": False,
            "ui_read_only": True,
            "ui_mutation_requests": False,
        },
        "gate_check": gate,
    }
    _write_json(STATE_PATH, state)
    _write_json(REPORT_DIR / f"okx_demo_24h_start_{stamp}.json", state)
    if return_code is not None:
        raise RuntimeError(f"OKX demo 24H process exited during startup with code {return_code}. See {stderr_path}")
    return state


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Start OKX demo-only 24H paper trading test safely.")
    parser.add_argument("--duration-seconds", type=int, default=24 * 3600)
    parser.add_argument("--poll-seconds", type=float, default=15.0)
    parser.add_argument("--startup-probe-seconds", type=float, default=5.0)
    parser.add_argument(
        "--strategy-profile",
        choices=["trend", "aggressive_high_leverage", "learning_sampler"],
        default=os.getenv("OKX_DEMO_24H_STRATEGY_PROFILE", "learning_sampler"),
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    auth, source = _load_credentials()
    gate = _gate_check(auth, source)
    env = _build_child_env(auth, gate["read_only_account_config_check"]["normalized_position_mode"])
    state = _start_child(args, env, gate)
    print(json.dumps({k: state[k] for k in ["run_name", "status", "pid", "stdout_log", "stderr_log"]}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    try:
        main()
    except (RuntimeError, OKXAPIError) as exc:
        _write_json(
            STATE_PATH,
            {
                "run_name": RUN_NAME,
                "status": "blocked",
                "blocked_at": _now(),
                "reason": str(exc),
            },
        )
        print(f"BLOCKED: {exc}", file=sys.stderr)
        raise SystemExit(2) from exc
