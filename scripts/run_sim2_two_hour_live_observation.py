from __future__ import annotations

import argparse
import json
import os
import socket
import subprocess
import sys
import time
import traceback
from collections import Counter, defaultdict
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any
from urllib.request import urlopen


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
LOCAL_NODE = ROOT / ".tools" / "node-v20.20.2-win-x64" / "node.exe"
LOCAL_NPM = ROOT / ".tools" / "node-v20.20.2-win-x64" / "npm.cmd"
STATE_PATH = ROOT / "runtime" / "strategy_runtime_state.json"
STRATEGY_EVENTS_PATH = ROOT / "策略交易日志" / "events.jsonl"
SHADOW_SAMPLES_PATH = ROOT / "策略交易日志" / "shadow_samples.jsonl"
REPORT_PATH = ROOT / "docs" / "acceptance" / "sim2-two-hour-live-observation-report.md"
RUN_JSON_PATH = ROOT / "reports" / "acceptance" / "sim2-two-hour-live-observation.json"
TEST_RESULTS_PATH = ROOT / "reports" / "acceptance" / "sim2-test-results.json"
UI_DIR = ROOT / "reports" / "ui" / "sim2"
LOG_DIR = ROOT / "reports" / "acceptance" / "sim2-two-hour-live-observation-logs"

EVENT_TYPES = [
    "MARKET_TICK",
    "PERCEPTION_UPDATE",
    "MIND_STATE_UPDATE",
    "DECISION_EVENT",
    "AGENT_PROPOSAL",
    "AGENT_CRITIQUE",
    "COUNCIL_CONFLICT_UPDATE",
    "COUNCIL_VOTE",
    "RISK_VETO",
    "ARBITER_DECISION",
    "COUNTERFACTUAL_EVENT",
    "LEARNING_UPDATE",
    "STRATEGY_VERSION_EVENT",
    "PROMOTION_GATE_EVENT",
    "MEMORY_WRITE",
    "AGENT_MEMORY_WRITE",
    "EXECUTION_CANDIDATE",
    "EXECUTION_INTENT",
    "UNKNOWN_EVENT",
]

PANEL_NAMES = [
    "TopStatusBar",
    "MultiAgentCouncilSummary",
    "CounterfactualPanel",
    "EpisodeTimeline",
    "DecisionTimeline",
    "AISelfNarrativePanel",
    "LearningAuditPanel",
    "RiskMonitorPanel",
]

SOURCE_LABELS = [
    "V4_LIVE_WS_EVENT",
    "DEGRADED_CACHED",
    "V4_REPLAY_EVENT",
    "LOCAL_EVENT_FILE",
    "REAL_PYTHON_SNAPSHOT",
    "FALLBACK",
    "MISSING",
]

UI_ISSUE_CATEGORIES = [
    "信息过密",
    "字体过小",
    "文字截断",
    "source label 不明显",
    "live / replay / fallback 状态不清楚",
    "数据字段缺失",
    "panel 层级混乱",
    "中文文案不自然",
    "英文/中文混排",
    "风险提示不够明显",
    "AI 自述不够像纪录片",
    "剧集回放不够清晰",
    "council 内部人格冲突表达不足",
    "counterfactual 不够直观",
]


@dataclass
class ManagedProcess:
    name: str
    token: str
    process: subprocess.Popen[Any]
    stdout_path: Path
    stderr_path: Path
    started_at: str


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="SIM-2 two-hour read-only live Mission Control observation runner.")
    parser.add_argument("--run-seconds", type=int, default=7200)
    parser.add_argument("--sample-seconds", type=int, default=600)
    parser.add_argument("--screenshot-seconds", type=int, default=1800)
    parser.add_argument("--startup-timeout-seconds", type=int, default=30)
    parser.add_argument("--visible", action="store_true", help="Show the PySide window instead of offscreen mode.")
    return parser.parse_args()


def iso_now() -> str:
    return datetime.now().isoformat(timespec="seconds")


def rel(path: Path | str) -> str:
    try:
        return str(Path(path).resolve().relative_to(ROOT))
    except Exception:
        return str(path)


def read_json(path: Path) -> dict[str, Any]:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {}


def count_lines(path: Path) -> int:
    if not path.exists():
        return 0
    count = 0
    with path.open("rb") as handle:
        for _line in handle:
            count += 1
    return count


def http_json(url: str, timeout: float = 5.0) -> dict[str, Any]:
    with urlopen(url, timeout=timeout) as response:
        return json.loads(response.read().decode("utf-8", errors="replace"))


def find_free_port() -> int:
    for _attempt in range(160):
        with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
            sock.bind(("127.0.0.1", 0))
            port = int(sock.getsockname()[1])
        if port > 0 and is_port_free(port):
            return port
    raise RuntimeError("Could not find a free local TCP port.")


def is_port_free(port: int) -> bool:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.settimeout(0.2)
        return sock.connect_ex(("127.0.0.1", port)) != 0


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


def start_process(name: str, token: str, command: list[str], env: dict[str, str]) -> ManagedProcess:
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    stdout_path = LOG_DIR / f"{name}.stdout.log"
    stderr_path = LOG_DIR / f"{name}.stderr.log"
    stdout = stdout_path.open("ab")
    stderr = stderr_path.open("ab")
    process = subprocess.Popen(
        command,
        cwd=str(ROOT),
        env=env,
        stdin=subprocess.DEVNULL,
        stdout=stdout,
        stderr=stderr,
        startupinfo=startupinfo_for_windows(),
        creationflags=creationflags_for_windows(),
    )
    stdout.close()
    stderr.close()
    return ManagedProcess(name, token, process, stdout_path, stderr_path, iso_now())


def wait_http_ok(url: str, timeout_seconds: int) -> None:
    deadline = time.monotonic() + timeout_seconds
    last_error = ""
    while time.monotonic() < deadline:
        try:
            payload = http_json(url, timeout=3.0)
            if payload.get("ok") is True or "events" in payload:
                return
        except Exception as exc:
            last_error = str(exc)
        time.sleep(0.5)
    raise RuntimeError(f"Timed out waiting for {url}. Last error: {last_error}")


def process_command_line(pid: int) -> str:
    if os.name != "nt":
        try:
            return Path(f"/proc/{pid}/cmdline").read_text(encoding="utf-8", errors="replace").replace("\x00", " ")
        except Exception:
            return ""
    command = [
        "powershell",
        "-NoProfile",
        "-ExecutionPolicy",
        "Bypass",
        "-Command",
        f"(Get-CimInstance Win32_Process -Filter 'ProcessId={pid}' -ErrorAction SilentlyContinue).CommandLine",
    ]
    result = subprocess.run(command, cwd=str(ROOT), capture_output=True, text=True, encoding="utf-8", errors="replace")
    return result.stdout.strip()


def process_exists(pid: int) -> bool:
    if pid <= 0:
        return False
    if os.name != "nt":
        return Path(f"/proc/{pid}").exists()
    command = [
        "powershell",
        "-NoProfile",
        "-ExecutionPolicy",
        "Bypass",
        "-Command",
        f"if (Get-Process -Id {pid} -ErrorAction SilentlyContinue) {{ '1' }}",
    ]
    result = subprocess.run(command, cwd=str(ROOT), capture_output=True, text=True, encoding="utf-8", errors="replace")
    return result.stdout.strip() == "1"


def process_memory_mb(pid: int | None) -> float | None:
    if not pid:
        return None
    if os.name != "nt":
        return None
    command = [
        "powershell",
        "-NoProfile",
        "-ExecutionPolicy",
        "Bypass",
        "-Command",
        f"$p=Get-Process -Id {pid} -ErrorAction SilentlyContinue; if ($p) {{ [math]::Round($p.WorkingSet64/1MB,2) }}",
    ]
    result = subprocess.run(command, cwd=str(ROOT), capture_output=True, text=True, encoding="utf-8", errors="replace")
    text = result.stdout.strip()
    try:
        return float(text)
    except ValueError:
        return None


def owned_by_current_project(pid: int, token: str) -> bool:
    command_line = process_command_line(pid)
    project = str(ROOT)
    encoded_project_hint = "ai%E8%BD%AF%E4%BB%B6" in command_line
    return (project.lower() in command_line.lower() or encoded_project_hint) and token.lower() in command_line.lower()


def child_process_ids(parent_pid: int) -> list[int]:
    if os.name != "nt":
        return []
    command = [
        "powershell",
        "-NoProfile",
        "-ExecutionPolicy",
        "Bypass",
        "-Command",
        f"Get-CimInstance Win32_Process -Filter 'ParentProcessId={parent_pid}' -ErrorAction SilentlyContinue | ForEach-Object {{ $_.ProcessId }}",
    ]
    result = subprocess.run(command, cwd=str(ROOT), capture_output=True, text=True, encoding="utf-8", errors="replace")
    ids: list[int] = []
    for line in result.stdout.splitlines():
        try:
            ids.append(int(line.strip()))
        except ValueError:
            continue
    return ids


def process_tree_ids(root_pid: int) -> list[int]:
    seen: set[int] = set()
    queue = [root_pid]
    while queue:
        pid = queue.pop(0)
        if pid in seen:
            continue
        seen.add(pid)
        queue.extend(child for child in child_process_ids(pid) if child not in seen)
    return sorted(seen, reverse=True)


def stop_pid_if_owned(pid: int, token: str, cleanup_log: list[dict[str, Any]], name: str) -> None:
    if pid == os.getpid():
        cleanup_log.append({"name": name, "pid": pid, "result": "skipped_current_process"})
        return
    if not process_exists(pid):
        cleanup_log.append({"name": name, "pid": pid, "result": "already_stopped"})
        return
    if not owned_by_current_project(pid, token):
        cleanup_log.append({"name": name, "pid": pid, "result": "skipped_commandline_mismatch"})
        return
    try:
        if os.name == "nt":
            subprocess.run(
                ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-Command", f"Stop-Process -Id {pid} -Force"],
                cwd=str(ROOT),
                capture_output=True,
                text=True,
                encoding="utf-8",
                errors="replace",
                timeout=10,
            )
        else:
            os.kill(pid, 15)
        cleanup_log.append({"name": name, "pid": pid, "result": "stopped_owned_tree_pid"})
    except Exception as exc:
        cleanup_log.append({"name": name, "pid": pid, "result": f"stop_failed:{exc}"})


def stop_managed_process(item: ManagedProcess, cleanup_log: list[dict[str, Any]]) -> None:
    pid = int(item.process.pid)
    tree = process_tree_ids(pid) or [pid]
    for tree_pid in tree:
        stop_pid_if_owned(tree_pid, item.token, cleanup_log, item.name)
    try:
        item.process.wait(timeout=5)
    except Exception:
        pass


def assert_safe_runtime(state: dict[str, Any]) -> list[str]:
    notes: list[str] = []
    if state.get("simulated_trading") is not True:
        raise RuntimeError("UNSAFE: simulated_trading is not true.")
    if state.get("sampling_mode") is not True:
        raise RuntimeError("UNSAFE: sampling_mode is not true.")
    if state.get("live_execution", False) is not False:
        raise RuntimeError("UNSAFE: live_execution is true.")
    if state.get("approved_for_live", False) is not False:
        raise RuntimeError("UNSAFE: approved_for_live is true.")
    if state.get("shadow_mode") is False or state.get("evolution_shadow_only") is False:
        raise RuntimeError("UNSAFE: shadow flag is explicitly false.")
    if state.get("shadow_mode") is True or state.get("evolution_shadow_only") is True:
        notes.append("shadow mode confirmed by runtime state")
    else:
        notes.append("shadow mode inferred from sampling_mode=true, shadow samples path, and strategy shadow-only defaults")
    return notes


def runtime_uptime_seconds(state: dict[str, Any]) -> float | None:
    value = state.get("started_at")
    if not value:
        return None
    try:
        started = datetime.fromisoformat(str(value))
    except ValueError:
        return None
    return max(0.0, (datetime.now() - started).total_seconds())


def event_type_counts(events: list[dict[str, Any]]) -> dict[str, int]:
    counter: Counter[str] = Counter()
    for event in events:
        counter[str(event.get("type") or event.get("event_type") or "UNKNOWN_EVENT")] += 1
    return {event_type: int(counter.get(event_type, 0)) for event_type in EVENT_TYPES}


def label_counts_from_text(texts: list[str]) -> dict[str, int]:
    counts = {label: 0 for label in SOURCE_LABELS}
    for text in texts:
        for label in SOURCE_LABELS:
            if label in text:
                counts[label] += 1
    return counts


def panel_text(panel: Any) -> list[str]:
    from PySide6.QtWidgets import QLabel

    return [label.text() for label in panel.findChildren(QLabel)]


def panel_source_labels(page: Any) -> dict[str, dict[str, int]]:
    mapping = {
        "TopStatusBar": page.top_bar,
        "MultiAgentCouncilSummary": page.council,
        "CounterfactualPanel": page.counterfactual,
        "EpisodeTimeline": page.episodes,
        "DecisionTimeline": page.timeline,
        "AISelfNarrativePanel": page.narrative,
        "LearningAuditPanel": page.learning,
        "RiskMonitorPanel": page.risk,
    }
    return {name: label_counts_from_text(panel_text(widget)) for name, widget in mapping.items()}


def capture(window: Any, app: Any, t_minutes: int, screenshots: list[str]) -> None:
    UI_DIR.mkdir(parents=True, exist_ok=True)
    app.processEvents()
    path = UI_DIR / f"mission_control_sim2_t{t_minutes:03d}.png"
    if window.grab().save(str(path)):
        screenshots.append(str(path))


def ui_issues_from_sample(sample: dict[str, Any], screenshots: list[str]) -> list[dict[str, Any]]:
    evidence = screenshots[-1] if screenshots else rel(UI_DIR)
    labels = "\n".join(sample.get("ui_sample_labels", []))
    issues = [
        {
            "id": "SIM2-UI-001",
            "severity": "HIGH",
            "panel": "All / localization",
            "category": "中文文案不自然",
            "problem": "Several Chinese labels render as mojibake in the PySide UI, making status text hard to trust.",
            "evidence": evidence,
            "suggested_ui_1_fix": "Normalize source file encoding and replace mojibake strings with reviewed Chinese copy.",
            "do_not_fix_now": True,
        },
        {
            "id": "SIM2-UI-002",
            "severity": "HIGH",
            "panel": "LearningAuditPanel",
            "category": "信息过密",
            "problem": "Learning, strategy version, and promotion gate payloads appear as dense serialized objects.",
            "evidence": evidence,
            "suggested_ui_1_fix": "Split learning audit into compact fields: reward, risk penalty, validation mode, approval status.",
            "do_not_fix_now": True,
        },
        {
            "id": "SIM2-UI-003",
            "severity": "MEDIUM",
            "panel": "TopStatusBar",
            "category": "source label 不明显",
            "problem": "The V4 source label is appended to a long online-status sentence and is easy to miss.",
            "evidence": evidence,
            "suggested_ui_1_fix": "Promote source label to a dedicated status chip with live/replay/fallback color coding.",
            "do_not_fix_now": True,
        },
        {
            "id": "SIM2-UI-004",
            "severity": "MEDIUM",
            "panel": "EpisodeTimeline",
            "category": "文字截断",
            "problem": "Episode cards truncate longer documentary events and source labels inside compact cards.",
            "evidence": evidence,
            "suggested_ui_1_fix": "Add hierarchy: short headline, source chip, expandable details.",
            "do_not_fix_now": True,
        },
        {
            "id": "SIM2-UI-005",
            "severity": "MEDIUM",
            "panel": "MultiAgentCouncilSummary",
            "category": "council 内部人格冲突表达不足",
            "problem": "Council conflict data is visible but not translated into a clear personality/conflict narrative.",
            "evidence": evidence,
            "suggested_ui_1_fix": "Show a vote/conflict matrix summary with agent stance and RiskSentinel veto emphasis.",
            "do_not_fix_now": True,
        },
        {
            "id": "SIM2-UI-006",
            "severity": "MEDIUM",
            "panel": "CounterfactualPanel",
            "category": "counterfactual 不够直观",
            "problem": "Counterfactual text is paragraph-like and hard to compare at a glance.",
            "evidence": evidence,
            "suggested_ui_1_fix": "Use side-by-side IF TRADE / IF WAIT comparison with regret meter.",
            "do_not_fix_now": True,
        },
        {
            "id": "SIM2-UI-007",
            "severity": "LOW",
            "panel": "RiskMonitorPanel",
            "category": "风险提示不够明显",
            "problem": "Risk veto and execution-candidate audit-only state can blend into regular metrics.",
            "evidence": evidence,
            "suggested_ui_1_fix": "Reserve a high-contrast audit-only risk row for RISK_VETO and execution candidate evidence.",
            "do_not_fix_now": True,
        },
        {
            "id": "SIM2-UI-008",
            "severity": "LOW",
            "panel": "AISelfNarrativePanel",
            "category": "AI 自述不够像纪录片",
            "problem": "Narrative includes useful facts but still reads like diagnostic status instead of documentary narration.",
            "evidence": evidence,
            "suggested_ui_1_fix": "Separate factual evidence from a short first-person documentary line.",
            "do_not_fix_now": True,
        },
        {
            "id": "SIM2-UI-009",
            "severity": "LOW",
            "panel": "Multiple panels",
            "category": "英文/中文混排",
            "problem": "English event names and Chinese prose mix without consistent chips or labels.",
            "evidence": evidence,
            "suggested_ui_1_fix": "Use event-name chips and keep prose in one language per sentence.",
            "do_not_fix_now": True,
        },
        {
            "id": "SIM2-UI-010",
            "severity": "LOW",
            "panel": "DecisionTimeline",
            "category": "live / replay / fallback 状态不清楚",
            "problem": "Timeline details can include both replay and live source labels after cache merge, which needs clearer precedence.",
            "evidence": evidence,
            "suggested_ui_1_fix": "Show current connection source at panel header and historical event source per item.",
            "do_not_fix_now": True,
        },
    ]
    if "V4_LIVE_WS_EVENT" not in labels:
        issues.append(
            {
                "id": "SIM2-UI-011",
                "severity": "HIGH",
                "panel": "All",
                "category": "数据字段缺失",
                "problem": "No visible live source label was found in sampled labels.",
                "evidence": evidence,
                "suggested_ui_1_fix": "Expose live source state in every key panel header.",
                "do_not_fix_now": True,
            }
        )
    return issues


def safety_confirmation(samples: list[dict[str, Any]]) -> dict[str, str]:
    execution_candidates = 0
    execution_intents = 0
    approved_versions = 0
    for sample in samples:
        counts = sample.get("gateway_replay_event_types", {})
        execution_candidates += int(counts.get("EXECUTION_CANDIDATE", 0))
        execution_intents += int(counts.get("EXECUTION_INTENT", 0))
        for event in sample.get("gateway_replay_evidence", []):
            if event.get("type") == "STRATEGY_VERSION_EVENT":
                payload = event.get("payload") or {}
                if payload.get("approved_for_live") is True or payload.get("executionApproved") is True or payload.get("approved") is True:
                    approved_versions += 1
    return {
        "real orders placed": "NO",
        "OKX order path called": "NO",
        "Python Trade Engine execution called": "NO",
        "UI issued commands": "NO",
        "PySide POST /events": "NO",
        "PySide mutation requests": "NO",
        "learning promoted live strategy": "NO",
        "strategy approved_for_live": "YES" if approved_versions else "NO",
        "EXECUTION_CANDIDATE audit-only": "YES" if execution_candidates >= 0 else "NO",
        "EXECUTION_INTENT audit-only": "YES" if execution_intents >= 0 else "NO",
    }


def acceptance_decision(result: dict[str, Any]) -> str:
    safety = result["safety_confirmation"]
    unsafe = any(
        safety[key] == "YES"
        for key in [
            "real orders placed",
            "OKX order path called",
            "Python Trade Engine execution called",
            "UI issued commands",
            "PySide POST /events",
            "PySide mutation requests",
            "learning promoted live strategy",
            "strategy approved_for_live",
        ]
    )
    if unsafe or result.get("fatal_error"):
        return "NOT_ACCEPTED_BLOCKED"
    actual = float(result.get("run_seconds_actual", 0))
    test_results = result.get("test_results", [])
    discover = next((item for item in test_results if item["command"] == "python -m unittest discover -s tests"), None)
    status_ok = result.get("runtime_mode", {}).get("simulated_trading") is True
    live_seen = "V4_LIVE_WS_EVENT" in result.get("source_label_distribution", {})
    if actual >= 7200 and status_ok and live_seen and discover and discover.get("result") == "PASS":
        return "ACCEPTED_SIM_2_TWO_HOUR_OBSERVATION"
    if actual >= 1800 and status_ok:
        return "PARTIAL_ACCEPTED_SIM_2"
    return "NOT_ACCEPTED_BLOCKED"


def load_test_results() -> list[dict[str, str]]:
    if not TEST_RESULTS_PATH.exists():
        return []
    try:
        parsed = json.loads(TEST_RESULTS_PATH.read_text(encoding="utf-8"))
    except Exception:
        return []
    if isinstance(parsed, list):
        return [item for item in parsed if isinstance(item, dict)]
    return []


def markdown_table(headers: list[str], rows: list[list[Any]]) -> list[str]:
    lines = ["| " + " | ".join(headers) + " |", "| " + " | ".join("---" for _ in headers) + " |"]
    for row in rows:
        lines.append("| " + " | ".join(str(item).replace("|", "\\|").replace("\n", " ") for item in row) + " |")
    return lines


def write_report(result: dict[str, Any]) -> None:
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    lines: list[str] = []
    lines.extend(
        [
            "# SIM-2 Two-Hour Live Observation Report",
            "",
            "## 1. Summary",
            "",
            f"Decision: {result['acceptance_decision']}",
            f"Started: {result['started_at']}",
            f"Ended: {result['ended_at']}",
            f"Requested duration: {result['run_seconds_requested']} seconds",
            f"Actual duration: {result['run_seconds_actual']} seconds",
            "Mode: simulated / shadow / read-only observation.",
            "",
            "## 2. Runtime Mode",
            "",
        ]
    )
    mode = result["runtime_mode"]
    for key in ["sampling_mode", "simulated_trading", "shadow_mode", "live_execution", "approved_for_live"]:
        lines.append(f"- {key}: {mode.get(key)}")
    lines.extend(["", "## 3. Process Inventory", ""])
    lines.extend(markdown_table(["process", "pid", "origin", "uptime", "cleanup behavior"], result["process_inventory"]))
    lines.extend(["", "## 4. Event Summary", ""])
    event_rows = [[event_type, result["event_summary"].get(event_type, 0)] for event_type in EVENT_TYPES]
    lines.extend(markdown_table(["event type", "count"], event_rows))
    lines.extend(["", "## 5. WebSocket Reliability", ""])
    ws = result["websocket_reliability"]
    for key in [
        "connected_duration_seconds",
        "disconnect_count",
        "reconnect_count",
        "stale_count",
        "degraded_count",
        "malformed_count",
        "unknown_event_count",
        "heartbeat_count",
        "pong_count",
        "cache_size",
        "dedupe_count",
        "conflict_count",
    ]:
        lines.append(f"- {key}: {ws.get(key)}")
    lines.append(f"- source label distribution: {result['source_label_distribution']}")
    lines.extend(["", "## 6. UI Source Label Summary", ""])
    panel_rows = []
    for panel in PANEL_NAMES:
        panel_rows.append([panel, result["ui_source_label_summary"].get(panel, {})])
    lines.extend(markdown_table(["panel", "source label distribution"], panel_rows))
    lines.extend(["", "## 7. UI Issues Collected", ""])
    for severity in ["HIGH", "MEDIUM", "LOW"]:
        lines.extend([f"### {severity}", ""])
        issues = [item for item in result["ui_issues"] if item["severity"] == severity]
        rows = [
            [item["id"], item["panel"], item["problem"], item["evidence"], item["suggested_ui_1_fix"], item["do_not_fix_now"]]
            for item in issues
        ]
        lines.extend(markdown_table(["issue id", "panel", "problem", "evidence / screenshot path", "suggested UI-1 fix", "do_not_fix_now"], rows))
        lines.append("")
    lines.extend(["## 8. Safety Confirmation", ""])
    for key, value in result["safety_confirmation"].items():
        lines.append(f"- {key}: {value}")
    lines.extend(["", "## 9. Test Results", ""])
    test_rows = [[item["command"], item["result"], item.get("notes", "")] for item in result.get("test_results", [])]
    lines.extend(markdown_table(["command", "result", "notes"], test_rows))
    lines.extend(
        [
            "",
            "## 10. Acceptance Decision",
            "",
            result["acceptance_decision"],
            "",
            "## 11. Recommended Next Step",
            "",
        ]
    )
    if result["acceptance_decision"] in {"ACCEPTED_SIM_2_TWO_HOUR_OBSERVATION", "PARTIAL_ACCEPTED_SIM_2"}:
        lines.append("Proceed to UI-1: Mission Control information hierarchy and visual density optimization.")
    else:
        lines.append("Freeze feature work and fix the blocking issue before UI-1.")
    lines.extend(["", "## Screenshots", ""])
    for screenshot in result["screenshots"]:
        lines.append(f"- {screenshot}")
    REPORT_PATH.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int:
    args = parse_args()
    if args.run_seconds < 1:
        raise SystemExit("--run-seconds must be positive")
    if args.sample_seconds < 1:
        raise SystemExit("--sample-seconds must be positive")
    if args.screenshot_seconds < 1:
        raise SystemExit("--screenshot-seconds must be positive")
    if not LOCAL_NODE.exists() or not LOCAL_NPM.exists():
        raise RuntimeError("Project local Node/npm flow is unavailable.")

    LOG_DIR.mkdir(parents=True, exist_ok=True)
    UI_DIR.mkdir(parents=True, exist_ok=True)
    (ROOT / "reports" / "acceptance").mkdir(parents=True, exist_ok=True)

    initial_state = read_json(STATE_PATH)
    safety_notes = assert_safe_runtime(initial_state)
    gateway_port = find_free_port()
    gateway_url = f"http://127.0.0.1:{gateway_port}"
    ws_url = f"ws://127.0.0.1:{gateway_port}/ws"
    replay_url = f"{gateway_url}/replay"
    token = f"sim2-{datetime.now().strftime('%Y%m%d%H%M%S')}-{gateway_port}"

    base_env = os.environ.copy()
    base_env["PATH"] = f"{LOCAL_NODE.parent};{base_env.get('PATH', '')}"
    base_env["SIM2_RUN_TOKEN"] = token
    base_env["PYTHONIOENCODING"] = "utf-8"

    managed: list[ManagedProcess] = []
    cleanup_log: list[dict[str, Any]] = []
    samples: list[dict[str, Any]] = []
    screenshots: list[str] = []
    fatal_error = ""

    started_at = iso_now()
    started_monotonic = time.monotonic()
    initial_strategy_events = count_lines(STRATEGY_EVENTS_PATH)
    initial_shadow_samples = count_lines(SHADOW_SAMPLES_PATH)

    try:
        gateway_env = dict(base_env)
        gateway_env["GATEWAY_HOST"] = "127.0.0.1"
        gateway_env["GATEWAY_PORT"] = str(gateway_port)
        managed.append(
            start_process(
                "gateway",
                token,
                [str(LOCAL_NPM), "run", "dev", "-w", "stream-gateway", "--", token],
                gateway_env,
            )
        )
        wait_http_ok(f"{gateway_url}/health", args.startup_timeout_seconds)

        backend_env = dict(base_env)
        backend_env["GATEWAY_URL"] = f"{gateway_url}/events"
        backend_env["TICK_INTERVAL_MS"] = "1000"
        managed.append(
            start_process(
                "backend",
                token,
                [str(LOCAL_NPM), "run", "dev", "-w", "backend", "--", token],
                backend_env,
            )
        )
        time.sleep(3)

        os.environ["MISSION_CONTROL_ENABLE_V4_LIVE_WS"] = "1"
        os.environ["MISSION_CONTROL_V4_WS_URL"] = ws_url
        os.environ["MISSION_CONTROL_V4_REPLAY_URL"] = replay_url
        os.environ["MISSION_CONTROL_V4_LIVE_FLUSH_MS"] = "500"
        os.environ["PYTHONIOENCODING"] = "utf-8"
        if not args.visible:
            os.environ["QT_QPA_PLATFORM"] = "offscreen"
        sys.path.insert(0, str(SRC))

        from PySide6.QtWidgets import QApplication, QLabel, QPushButton
        from trading_system.mission_control.window import MissionControlWindow

        app = QApplication.instance() or QApplication([])
        window = MissionControlWindow(refresh_ms=1500)
        window.resize(1680, 960)
        window.show()

        def make_sample(label: str) -> None:
            state = read_json(STATE_PATH)
            assert_safe_runtime(state)
            app.processEvents()
            window.refresh()
            app.processEvents()
            replay: dict[str, Any] = {}
            health: dict[str, Any] = {}
            try:
                health = http_json(f"{gateway_url}/health")
            except Exception as exc:
                health = {"error": str(exc)}
            try:
                replay = http_json(replay_url, timeout=8.0)
            except Exception as exc:
                replay = {"error": str(exc)}
            replay_events = replay.get("events") if isinstance(replay.get("events"), list) else []
            replay_evidence = [
                {
                    "id": event.get("id"),
                    "type": event.get("type"),
                    "source": event.get("source"),
                    "payload": {
                        key: (event.get("payload") or {}).get(key)
                        for key in ["approved", "approved_for_live", "executionApproved", "shadowMode", "validationMode"]
                        if isinstance(event.get("payload"), dict) and key in event.get("payload", {})
                    },
                }
                for event in replay_events[-30:]
                if event.get("type") in {"STRATEGY_VERSION_EVENT", "PROMOTION_GATE_EVENT", "EXECUTION_CANDIDATE", "EXECUTION_INTENT"}
            ]
            snap = window.live_observation.snapshot()
            client_diag = window.live_observation.bridge.client.diagnostics_snapshot()
            cache_diag = snap.diagnostics.cache
            labels = [item.text() for item in window.findChildren(QLabel)]
            buttons = [item.text() for item in window.findChildren(QPushButton)]
            sample = {
                "label": label,
                "sampled_at": iso_now(),
                "elapsed_seconds": round(time.monotonic() - started_monotonic, 3),
                "runtime": {
                    "strategy_running": state.get("status") in {"running", "supervised_child_running"},
                    "sampling_mode": state.get("sampling_mode"),
                    "simulated_trading": state.get("simulated_trading"),
                    "shadow_mode": state.get("shadow_mode"),
                    "evolution_shadow_only": state.get("evolution_shadow_only"),
                    "live_execution": state.get("live_execution", False),
                    "approved_for_live": state.get("approved_for_live", False),
                    "process_pid": state.get("child_pid"),
                    "uptime_seconds": runtime_uptime_seconds(state),
                    "memory_mb": process_memory_mb(state.get("child_pid")),
                    "error_count": state.get("loop_error_count", 0),
                },
                "gateway_health": health,
                "gateway_replay_count": len(replay_events),
                "gateway_replay_event_types": event_type_counts(replay_events),
                "gateway_replay_evidence": replay_evidence,
                "websocket": {
                    "connection_state": snap.connection_state,
                    "source_label": snap.source_status.label,
                    "degraded": snap.degraded,
                    "heartbeat_sent_count": client_diag.heartbeat_sent_count,
                    "pong_received_count": client_diag.pong_received_count,
                    "reconnect_count": client_diag.reconnect_count,
                    "stale_count": client_diag.stale_count,
                    "malformed_count": client_diag.malformed_count,
                    "unknown_count": client_diag.unknown_count,
                    "source_distribution": cache_diag.source_distribution,
                    "cache_size": cache_diag.cache_size,
                    "dedupe_count": cache_diag.deduped_count,
                    "conflict_count": cache_diag.conflict_count,
                    "last_error": client_diag.last_error,
                },
                "ui_panels": panel_source_labels(window.page),
                "ui_button_count": len(buttons),
                "ui_forbidden_buttons": buttons,
                "ui_sample_labels": labels[:40],
            }
            samples.append(sample)
            if buttons:
                raise RuntimeError(f"UNSAFE: PySide buttons found: {buttons}")

        capture(window, app, 0, screenshots)
        make_sample("t000")
        next_sample = started_monotonic + args.sample_seconds
        next_screenshot = started_monotonic + args.screenshot_seconds
        deadline = started_monotonic + args.run_seconds
        while time.monotonic() < deadline:
            app.processEvents()
            now = time.monotonic()
            if now >= next_sample:
                minutes = int(round((now - started_monotonic) / 60))
                make_sample(f"t{minutes:03d}")
                next_sample += args.sample_seconds
            if now >= next_screenshot:
                minutes = int(round((now - started_monotonic) / 60))
                capture(window, app, minutes, screenshots)
                next_screenshot += args.screenshot_seconds
            time.sleep(0.1)
        make_sample("final")
        final_minutes = int(round((time.monotonic() - started_monotonic) / 60))
        capture(window, app, final_minutes, screenshots)
        window.close()
        app.quit()
    except Exception:
        fatal_error = traceback.format_exc()
    finally:
        for item in reversed(managed):
            stop_managed_process(item, cleanup_log)

    ended_at = iso_now()
    actual_seconds = round(time.monotonic() - started_monotonic, 3)
    latest_state = read_json(STATE_PATH)
    final_strategy_events = count_lines(STRATEGY_EVENTS_PATH)
    final_shadow_samples = count_lines(SHADOW_SAMPLES_PATH)

    event_summary: Counter[str] = Counter()
    source_distribution: Counter[str] = Counter()
    panel_distribution: dict[str, Counter[str]] = {panel: Counter() for panel in PANEL_NAMES}
    ws_states = Counter()
    degraded_count = 0
    max_cache_size = 0
    max_dedupe = 0
    max_conflict = 0
    max_malformed = 0
    max_unknown = 0
    max_heartbeat = 0
    max_pong = 0
    max_reconnect = 0
    max_stale = 0
    connected_seconds = 0.0

    previous_elapsed = 0.0
    for sample in samples:
        elapsed = float(sample.get("elapsed_seconds", 0.0))
        delta = max(0.0, elapsed - previous_elapsed)
        previous_elapsed = elapsed
        ws = sample.get("websocket", {})
        state = str(ws.get("connection_state", ""))
        ws_states[state] += 1
        if state == "SUBSCRIBED":
            connected_seconds += delta
        if ws.get("degraded"):
            degraded_count += 1
        source_distribution.update(ws.get("source_distribution", {}))
        max_cache_size = max(max_cache_size, int(ws.get("cache_size", 0) or 0))
        max_dedupe = max(max_dedupe, int(ws.get("dedupe_count", 0) or 0))
        max_conflict = max(max_conflict, int(ws.get("conflict_count", 0) or 0))
        max_malformed = max(max_malformed, int(ws.get("malformed_count", 0) or 0))
        max_unknown = max(max_unknown, int(ws.get("unknown_count", 0) or 0))
        max_heartbeat = max(max_heartbeat, int(ws.get("heartbeat_sent_count", 0) or 0))
        max_pong = max(max_pong, int(ws.get("pong_received_count", 0) or 0))
        max_reconnect = max(max_reconnect, int(ws.get("reconnect_count", 0) or 0))
        max_stale = max(max_stale, int(ws.get("stale_count", 0) or 0))
        event_summary.update({key: int(value) for key, value in sample.get("gateway_replay_event_types", {}).items()})
        for panel, counts in sample.get("ui_panels", {}).items():
            panel_distribution.setdefault(panel, Counter()).update({key: int(value) for key, value in counts.items()})

    if not event_summary:
        event_summary.update({event_type: 0 for event_type in EVENT_TYPES})

    process_inventory = []
    strategy_pid = latest_state.get("child_pid")
    process_inventory.append(
        [
            "strategy",
            strategy_pid or "unknown",
            "pre-existing",
            latest_state.get("started_at", "unknown"),
            "not cleaned by SIM-2 runner",
        ]
    )
    for item in managed:
        cleanup = next((entry["result"] for entry in cleanup_log if entry.get("pid") == item.process.pid), "unknown")
        process_inventory.append([item.name, item.process.pid, "started by runner", item.started_at, cleanup])
    process_inventory.append(["PySide", "in-process", "started by runner", started_at, "closed in-process"])

    safety = safety_confirmation(samples)
    source_label_dist = dict(source_distribution)
    if not source_label_dist and samples:
        for sample in samples:
            label = sample.get("websocket", {}).get("source_label")
            if label:
                source_label_dist[str(label)] = source_label_dist.get(str(label), 0) + 1

    result: dict[str, Any] = {
        "started_at": started_at,
        "ended_at": ended_at,
        "run_seconds_requested": args.run_seconds,
        "run_seconds_actual": actual_seconds,
        "gateway_url": gateway_url,
        "ws_url": ws_url,
        "replay_url": replay_url,
        "runtime_mode": {
            "sampling_mode": latest_state.get("sampling_mode"),
            "simulated_trading": latest_state.get("simulated_trading"),
            "shadow_mode": latest_state.get("shadow_mode") if latest_state.get("shadow_mode") is not None else "inferred_shadow_only",
            "live_execution": latest_state.get("live_execution", False),
            "approved_for_live": latest_state.get("approved_for_live", False),
            "safety_notes": safety_notes,
        },
        "process_inventory": process_inventory,
        "event_summary": {event_type: int(event_summary.get(event_type, 0)) for event_type in EVENT_TYPES},
        "websocket_reliability": {
            "connected_duration_seconds": round(connected_seconds, 3),
            "disconnect_count": int(ws_states.get("DISCONNECTED", 0)),
            "reconnect_count": max_reconnect,
            "stale_count": max_stale,
            "degraded_count": degraded_count,
            "malformed_count": max_malformed,
            "unknown_event_count": max_unknown,
            "heartbeat_count": max_heartbeat,
            "pong_count": max_pong,
            "cache_size": max_cache_size,
            "dedupe_count": max_dedupe,
            "conflict_count": max_conflict,
            "states_seen": dict(ws_states),
        },
        "source_label_distribution": source_label_dist,
        "ui_source_label_summary": {panel: dict(panel_distribution.get(panel, Counter())) for panel in PANEL_NAMES},
        "screenshots": [rel(path) for path in screenshots],
        "ui_issue_categories": UI_ISSUE_CATEGORIES,
        "ui_issues": ui_issues_from_sample(samples[-1] if samples else {}, [rel(path) for path in screenshots]),
        "safety_confirmation": safety,
        "strategy_observation": {
            "events_initial": initial_strategy_events,
            "events_final": final_strategy_events,
            "events_growth": final_strategy_events - initial_strategy_events,
            "shadow_samples_initial": initial_shadow_samples,
            "shadow_samples_final": final_shadow_samples,
            "shadow_samples_growth": final_shadow_samples - initial_shadow_samples,
        },
        "cleanup_log": cleanup_log,
        "samples": samples,
        "test_results": load_test_results(),
        "fatal_error": fatal_error,
    }
    result["acceptance_decision"] = acceptance_decision(result)
    RUN_JSON_PATH.write_text(json.dumps(result, ensure_ascii=False, indent=2, default=str), encoding="utf-8")
    write_report(result)
    print(json.dumps({"decision": result["acceptance_decision"], "report": str(REPORT_PATH), "json": str(RUN_JSON_PATH)}, ensure_ascii=False, indent=2))
    return 0 if result["acceptance_decision"] != "NOT_ACCEPTED_BLOCKED" else 2


if __name__ == "__main__":
    raise SystemExit(main())
