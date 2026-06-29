from __future__ import annotations

import json
import os
import subprocess
import sys
from datetime import datetime
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
STATE_PATH = ROOT / "runtime" / "okx_demo_24h_paper_trading_state.json"


def _now() -> str:
    return datetime.now().isoformat(timespec="seconds")


def _process_command_line(pid: int) -> str:
    if os.name != "nt":
        return ""
    command = [
        "powershell",
        "-NoProfile",
        "-Command",
        f"(Get-CimInstance Win32_Process -Filter \"ProcessId={pid}\").CommandLine",
    ]
    result = subprocess.run(
        command,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=10,
    )
    return result.stdout.strip()


def main() -> None:
    if not STATE_PATH.exists():
        raise SystemExit(f"State file not found: {STATE_PATH}")
    state = json.loads(STATE_PATH.read_text(encoding="utf-8"))
    pid = int(state.get("pid") or 0)
    if not pid:
        raise SystemExit("No PID recorded in state file.")
    command_line = _process_command_line(pid)
    root_text = str(ROOT)
    if root_text not in command_line or "run_okx_demo_autotrader_3d.py" not in command_line:
        raise SystemExit(f"Refusing to stop PID {pid}; command line is not the expected project runner.")
    subprocess.run(["taskkill", "/PID", str(pid), "/T"], check=False)
    state["status"] = "stop_requested"
    state["stop_requested_at"] = _now()
    state["stop_validated_command_line"] = command_line
    STATE_PATH.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"Stop requested for OKX demo 24H PID {pid}.")


if __name__ == "__main__":
    main()
