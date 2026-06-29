from __future__ import annotations

import json
import os
import subprocess
from datetime import datetime
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
STATE_PATH = ROOT / "runtime" / "okx_demo_24h_paper_trading_state.json"
SAMPLES_PATH = ROOT / "reports" / "okx_demo_24h" / "samples.jsonl"
EVENTS_PATH = ROOT / "策略交易日志" / "events.jsonl"


def _now() -> str:
    return datetime.now().isoformat(timespec="seconds")


def _tail_event_counts(limit: int = 5000) -> dict[str, int]:
    if not EVENTS_PATH.exists():
        return {}
    lines = EVENTS_PATH.read_text(encoding="utf-8", errors="replace").splitlines()
    counts: dict[str, int] = {}
    for line in lines[-limit:]:
        try:
            payload = json.loads(line)
        except json.JSONDecodeError:
            counts["MALFORMED"] = counts.get("MALFORMED", 0) + 1
            continue
        event_type = str(payload.get("event") or payload.get("type") or "UNKNOWN")
        counts[event_type] = counts.get(event_type, 0) + 1
    return counts


def _process(pid: int) -> dict[str, object]:
    if os.name != "nt":
        return {"pid": pid}
    command = (
        f"$p=Get-CimInstance Win32_Process -Filter \"ProcessId={pid}\"; "
        "if ($p) { "
        "$perf=Get-Process -Id $p.ProcessId; "
        "[pscustomobject]@{ ProcessId=$p.ProcessId; CommandLine=$p.CommandLine; CreationDate=$p.CreationDate; "
        "WorkingSet64=$perf.WorkingSet64; CPU=$perf.CPU } | ConvertTo-Json -Compress "
        "}"
    )
    result = subprocess.run(
        ["powershell", "-NoProfile", "-Command", command],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=10,
    )
    text = result.stdout.strip()
    if not text:
        return {"pid": pid, "running": False}
    try:
        data = json.loads(text)
    except json.JSONDecodeError:
        return {"pid": pid, "running": True, "raw": text}
    data["running"] = True
    return data


def main() -> None:
    state = json.loads(STATE_PATH.read_text(encoding="utf-8")) if STATE_PATH.exists() else {}
    pid = int(state.get("pid") or 0)
    sample = {
        "sampled_at": _now(),
        "run_name": state.get("run_name"),
        "status": state.get("status"),
        "pid": pid,
        "process": _process(pid) if pid else {"running": False},
        "safety": state.get("safety", {}),
        "gate_check": {
            "credential_source": (state.get("gate_check") or {}).get("credential_source"),
            "forced_headers": (state.get("gate_check") or {}).get("forced_headers"),
            "read_only_account_check": (state.get("gate_check") or {}).get("read_only_account_check"),
            "read_only_account_config_check": (state.get("gate_check") or {}).get("read_only_account_config_check"),
        },
        "recent_event_counts": _tail_event_counts(),
    }
    SAMPLES_PATH.parent.mkdir(parents=True, exist_ok=True)
    with SAMPLES_PATH.open("a", encoding="utf-8") as file:
        file.write(json.dumps(sample, ensure_ascii=False) + "\n")
    print(json.dumps(sample, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
