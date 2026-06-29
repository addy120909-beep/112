from __future__ import annotations

import argparse
import json
import os
import shlex
import subprocess
import sys
import time
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any, Sequence


ROOT = Path(__file__).resolve().parents[1]
STRATEGY_PATH = ROOT / "scripts" / "run_dual_core_arbitrage_evolver_v3.py"
STATE_PATH = ROOT / "runtime" / "strategy_runtime_state.json"
LOG_DIR = ROOT / "策略交易日志"
EVENTS_PATH = LOG_DIR / "events.jsonl"
STDOUT_PATH = LOG_DIR / "runtime_dual_core_v3_supervised_stdout.log"
STDERR_PATH = LOG_DIR / "runtime_dual_core_v3_supervised_stderr.log"

DEFAULT_DURATION_SECONDS = 2 * 24 * 3600
DEFAULT_CHECK_SECONDS = 30
DEFAULT_STALE_SECONDS = 5 * 60


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Watchdog supervisor for the dual-core OKX demo strategy.")
    parser.add_argument("--check-seconds", type=int, default=DEFAULT_CHECK_SECONDS)
    parser.add_argument("--stale-seconds", type=int, default=DEFAULT_STALE_SECONDS)
    parser.add_argument("--duration-seconds", type=int, default=DEFAULT_DURATION_SECONDS)
    parser.add_argument(
        "--strategy-args",
        default="",
        help="Extra strategy arguments. Use quotes, for example: --strategy-args \"--poll-seconds 5\".",
    )
    return parser.parse_args()


def utc_local_now() -> datetime:
    return datetime.now()


def iso_now() -> str:
    return utc_local_now().isoformat(timespec="seconds")


def write_event(event: str, **payload: Any) -> None:
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    record = {
        "ts": iso_now(),
        "event": event,
        "supervisor": "dual_core_strategy_supervisor",
        **payload,
    }
    with EVENTS_PATH.open("a", encoding="utf-8") as file:
        file.write(json.dumps(record, ensure_ascii=False, default=str) + "\n")


def write_runtime_status(status: str, **payload: Any) -> None:
    STATE_PATH.parent.mkdir(parents=True, exist_ok=True)
    existing: dict[str, Any] = {}
    if STATE_PATH.exists():
        try:
            existing = json.loads(STATE_PATH.read_text(encoding="utf-8"))
        except Exception:
            existing = {}
    existing.update(
        {
            "updated_at": iso_now(),
            "status": status,
            "supervisor_active": True,
            "simulated_trading": True,
            **payload,
        }
    )
    STATE_PATH.write_text(json.dumps(existing, ensure_ascii=False, indent=2, default=str), encoding="utf-8")


def split_strategy_args(value: str) -> list[str]:
    if not value.strip():
        return []
    return shlex.split(value, posix=False)


def strategy_command(args: argparse.Namespace) -> list[str]:
    command = [
        sys.executable,
        str(STRATEGY_PATH),
        "--sampling-mode",
        "--duration-seconds",
        str(args.duration_seconds),
    ]
    command.extend(split_strategy_args(args.strategy_args))
    return command


def startupinfo_for_windows() -> subprocess.STARTUPINFO | None:
    if os.name != "nt":
        return None
    startupinfo = subprocess.STARTUPINFO()
    startupinfo.dwFlags |= subprocess.STARTF_USESHOWWINDOW
    startupinfo.wShowWindow = subprocess.SW_HIDE
    return startupinfo


def creationflags_for_windows() -> int:
    if os.name != "nt":
        return 0
    return subprocess.CREATE_NO_WINDOW


def process_label(command: Sequence[str]) -> str:
    return subprocess.list2cmdline(list(command)) if os.name == "nt" else shlex.join(command)


class DualCoreStrategySupervisor:
    def __init__(self, args: argparse.Namespace) -> None:
        self.args = args
        self.command = strategy_command(args)
        self.started_at = utc_local_now()
        self.deadline_at = self.started_at + timedelta(seconds=max(1, args.duration_seconds))
        self.restart_count = 0
        self.process: subprocess.Popen[str] | None = None
        self.child_started_wall_time = 0.0
        self.child_started_monotonic = 0.0
        self.stdout_file = None
        self.stderr_file = None

    def run(self) -> int:
        self._validate_args()
        write_event(
            "dual_core_supervisor_started",
            command=self.command,
            command_line=process_label(self.command),
            check_seconds=self.args.check_seconds,
            stale_seconds=self.args.stale_seconds,
            duration_seconds=self.args.duration_seconds,
            simulated_trading=True,
            deadline_at=self.deadline_at.isoformat(timespec="seconds"),
        )
        write_runtime_status(
            "supervising",
            strategy_profile="dual_core_arbitrage_evolver_v3_1",
            sampling_mode=True,
            deadline_at=self.deadline_at.isoformat(timespec="seconds"),
            restart_count=self.restart_count,
        )
        self._start_strategy(reason="initial_start")
        try:
            while utc_local_now() < self.deadline_at:
                time.sleep(max(1, self.args.check_seconds))
                if utc_local_now() >= self.deadline_at:
                    break
                self._check_once()
        except KeyboardInterrupt:
            write_event("dual_core_supervisor_stop_signal_received", restart_count=self.restart_count)
        finally:
            self._stop_strategy(reason="supervisor_finished")
            self._close_logs()
            write_event("dual_core_supervisor_finished", restart_count=self.restart_count)
        return 0

    def _validate_args(self) -> None:
        if self.args.check_seconds < 1:
            raise SystemExit("--check-seconds must be at least 1.")
        if self.args.stale_seconds < 1:
            raise SystemExit("--stale-seconds must be at least 1.")
        if self.args.duration_seconds < 1:
            raise SystemExit("--duration-seconds must be at least 1.")
        if not STRATEGY_PATH.exists():
            raise SystemExit(f"Strategy script not found: {STRATEGY_PATH}")

    def _check_once(self) -> None:
        process = self.process
        if process is None:
            self._restart_strategy(reason="missing_process_handle")
            return

        return_code = process.poll()
        if return_code is not None:
            self._restart_strategy(reason="process_exited", return_code=return_code)
            return

        stale_for = self._state_stale_seconds()
        if stale_for is not None and stale_for > self.args.stale_seconds:
            self._restart_strategy(reason="runtime_state_stale", stale_seconds=round(stale_for, 3))

    def _state_stale_seconds(self) -> float | None:
        if not STATE_PATH.exists():
            return max(0.0, time.monotonic() - self.child_started_monotonic)
        try:
            last_update_time = max(STATE_PATH.stat().st_mtime, self.child_started_wall_time)
            return max(0.0, time.time() - last_update_time)
        except OSError as exc:
            write_event("dual_core_supervisor_state_check_failed", error=str(exc), state_path=str(STATE_PATH))
            return None

    def _restart_strategy(self, reason: str, **payload: Any) -> None:
        self.restart_count += 1
        write_event(
            "dual_core_supervisor_restart",
            reason=reason,
            restart_count=self.restart_count,
            **payload,
        )
        write_runtime_status("restarting", restart_count=self.restart_count, last_supervisor_reason=reason)
        self._stop_strategy(reason=f"restart:{reason}")
        self._start_strategy(reason=reason)

    def _start_strategy(self, reason: str) -> None:
        env = os.environ.copy()
        env["OKX_SIMULATED_TRADING"] = "1"
        LOG_DIR.mkdir(parents=True, exist_ok=True)
        self._close_logs()
        self.stdout_file = STDOUT_PATH.open("a", encoding="utf-8")
        self.stderr_file = STDERR_PATH.open("a", encoding="utf-8")
        self.child_started_wall_time = time.time()
        self.child_started_monotonic = time.monotonic()
        self.process = subprocess.Popen(
            self.command,
            cwd=str(ROOT),
            env=env,
            stdin=subprocess.DEVNULL,
            stdout=self.stdout_file,
            stderr=self.stderr_file,
            text=True,
            startupinfo=startupinfo_for_windows(),
            creationflags=creationflags_for_windows(),
        )
        write_event(
            "dual_core_supervisor_child_started",
            reason=reason,
            pid=self.process.pid,
            restart_count=self.restart_count,
            command=self.command,
            simulated_trading=True,
        )
        write_runtime_status("supervised_child_running", child_pid=self.process.pid, restart_count=self.restart_count)

    def _stop_strategy(self, reason: str) -> None:
        process = self.process
        if process is None:
            return
        if process.poll() is not None:
            write_event(
                "dual_core_supervisor_child_already_stopped",
                reason=reason,
                return_code=process.returncode,
                restart_count=self.restart_count,
            )
            self.process = None
            return

        write_event("dual_core_supervisor_child_stopping", reason=reason, pid=process.pid)
        process.terminate()
        try:
            process.wait(timeout=20)
            write_event(
                "dual_core_supervisor_child_stopped",
                reason=reason,
                return_code=process.returncode,
                restart_count=self.restart_count,
            )
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait(timeout=10)
            write_event(
                "dual_core_supervisor_child_killed",
                reason=reason,
                return_code=process.returncode,
                restart_count=self.restart_count,
            )
        finally:
            self.process = None

    def _close_logs(self) -> None:
        for handle in (self.stdout_file, self.stderr_file):
            if handle is not None and not handle.closed:
                handle.close()
        self.stdout_file = None
        self.stderr_file = None


def main() -> int:
    supervisor = DualCoreStrategySupervisor(parse_args())
    return supervisor.run()


if __name__ == "__main__":
    raise SystemExit(main())
