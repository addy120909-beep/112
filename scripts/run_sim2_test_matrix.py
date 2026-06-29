from __future__ import annotations

import json
import subprocess
import time
from datetime import datetime
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
LOCAL_NODE_DIR = ROOT / ".tools" / "node-v20.20.2-win-x64"
LOCAL_NPM = LOCAL_NODE_DIR / "npm.cmd"
RESULTS_PATH = ROOT / "reports" / "acceptance" / "sim2-test-results.json"
LOG_DIR = ROOT / "reports" / "acceptance" / "sim2-test-logs"


PYTHON_COMMANDS = [
    "python -m unittest tests.test_pyside_v4_live_ws_client",
    "python -m unittest tests.test_pyside_v4_live_event_cache",
    "python -m unittest tests.test_pyside_v4_live_event_cache_bridge",
    "python -m unittest tests.test_pyside_v4_live_view_model_overlay",
    "python -m unittest tests.test_pyside_v4_live_ui_integration",
    "python -m unittest tests.test_pyside_v4_live_reconnect",
    "python -m unittest tests.test_pyside_v4_live_degraded_mode",
    "python -m unittest tests.test_pyside_v4_live_smoke_safety",
    "python -m unittest tests.test_pyside_v4_replay_adapter",
    "python -m unittest tests.test_mission_control",
    "python -m unittest discover -s tests",
    r"powershell -NoProfile -ExecutionPolicy Bypass -File scripts\check_project_status.ps1",
]

NODE_COMMANDS = [
    "npm run selftest:council -w backend",
    "npm run selftest:learning -w backend",
    "npm run replay:bridge -w backend",
]


def now_id() -> str:
    return datetime.now().strftime("%Y%m%d-%H%M%S")


def run(command_text: str, index: int) -> dict[str, str]:
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    env = None
    shell_command = command_text
    if command_text.startswith("npm "):
        shell_command = f'"{LOCAL_NPM}" {command_text[4:]}'
        env = {"PATH": f"{LOCAL_NODE_DIR};"}
    started = time.monotonic()
    log_base = LOG_DIR / f"{index:02d}-{command_text.split()[0].replace(':', '_')}-{now_id()}"
    stdout_path = log_base.with_suffix(".stdout.log")
    stderr_path = log_base.with_suffix(".stderr.log")
    merged_env = None
    if env is not None:
        import os

        merged_env = os.environ.copy()
        for key, value in env.items():
            if key == "PATH":
                merged_env[key] = value + merged_env.get(key, "")
            else:
                merged_env[key] = value
    result = subprocess.run(
        shell_command,
        cwd=str(ROOT),
        shell=True,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        env=merged_env,
    )
    stdout_path.write_text(result.stdout, encoding="utf-8", errors="replace")
    stderr_path.write_text(result.stderr, encoding="utf-8", errors="replace")
    notes = (result.stdout + "\n" + result.stderr).strip().splitlines()
    note = notes[-1] if notes else ""
    return {
        "command": command_text,
        "result": "PASS" if result.returncode == 0 else "FAIL",
        "notes": f"exit={result.returncode}; seconds={time.monotonic() - started:.2f}; {note}; stdout={stdout_path}; stderr={stderr_path}",
    }


def main() -> int:
    if not LOCAL_NPM.exists():
        raise RuntimeError(f"Local npm missing: {LOCAL_NPM}")
    RESULTS_PATH.parent.mkdir(parents=True, exist_ok=True)
    results = []
    for index, command in enumerate(PYTHON_COMMANDS + NODE_COMMANDS, start=1):
        result = run(command, index)
        results.append(result)
        RESULTS_PATH.write_text(json.dumps(results, ensure_ascii=False, indent=2), encoding="utf-8")
        print(json.dumps(result, ensure_ascii=False))
    return 0 if all(item["result"] == "PASS" for item in results) else 1


if __name__ == "__main__":
    raise SystemExit(main())
