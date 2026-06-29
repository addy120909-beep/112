from __future__ import annotations

import argparse
import json
import os
import sys
import time
import traceback
from collections import Counter
from datetime import datetime
from pathlib import Path
from typing import Any
from urllib.request import urlopen


ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
STATE_PATH = ROOT / "runtime" / "strategy_runtime_state.json"
STRATEGY_EVENTS_PATH = ROOT / "策略交易日志" / "events.jsonl"
SHADOW_SAMPLES_PATH = ROOT / "策略交易日志" / "shadow_samples.jsonl"


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Read-only SIM-2 observer for PySide V4 live Mission Control.")
    parser.add_argument("--run-seconds", type=int, default=1800)
    parser.add_argument("--sample-seconds", type=int, default=30)
    parser.add_argument("--gateway-url", default="http://127.0.0.1:8787")
    parser.add_argument("--report-dir", default=str(ROOT / "reports" / "acceptance"))
    return parser.parse_args()


def iso_now() -> str:
    return datetime.now().isoformat(timespec="seconds")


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
        body = response.read().decode("utf-8", errors="replace")
    return json.loads(body)


def assert_safe_runtime(state: dict[str, Any]) -> list[str]:
    notes: list[str] = []
    if state.get("simulated_trading") is not True:
        raise RuntimeError("UNSAFE: runtime simulated_trading is not true.")
    if state.get("sampling_mode") is not True:
        raise RuntimeError("UNSAFE: runtime sampling_mode is not true.")
    if state.get("live_execution", False) is not False:
        raise RuntimeError("UNSAFE: runtime live_execution is true.")
    if state.get("approved_for_live", False) is not False:
        raise RuntimeError("UNSAFE: runtime approved_for_live is true.")
    if state.get("shadow_mode") is False or state.get("evolution_shadow_only") is False:
        raise RuntimeError("UNSAFE: runtime shadow flag is explicitly false.")
    if state.get("shadow_mode") is True or state.get("evolution_shadow_only") is True:
        notes.append("shadow flag confirmed from runtime state")
    else:
        notes.append("shadow mode inferred from sampling_mode=true and shadow-only strategy defaults; no explicit false flag found")
    return notes


def event_type_counts(events: list[dict[str, Any]]) -> dict[str, int]:
    counter: Counter[str] = Counter()
    for event in events:
        counter[str(event.get("type") or event.get("event_type") or "UNKNOWN")] += 1
    return dict(counter.most_common())


def main() -> int:
    args = parse_args()
    if args.run_seconds < 1:
        raise SystemExit("--run-seconds must be positive")
    if args.sample_seconds < 1:
        raise SystemExit("--sample-seconds must be positive")

    run_id = datetime.now().strftime("%Y%m%d-%H%M%S")
    report_dir = Path(args.report_dir) / f"sim-2-live-observation-{run_id}"
    screenshot_dir = report_dir / "screenshots"
    report_dir.mkdir(parents=True, exist_ok=True)
    screenshot_dir.mkdir(parents=True, exist_ok=True)

    state = read_json(STATE_PATH)
    safety_notes = assert_safe_runtime(state)

    gateway_url = args.gateway_url.rstrip("/")
    os.environ["QT_QPA_PLATFORM"] = "offscreen"
    os.environ["MISSION_CONTROL_ENABLE_V4_LIVE_WS"] = "1"
    os.environ["MISSION_CONTROL_V4_WS_URL"] = gateway_url.replace("http://", "ws://").replace("https://", "wss://") + "/ws"
    os.environ["MISSION_CONTROL_V4_REPLAY_URL"] = gateway_url + "/replay"
    os.environ.setdefault("MISSION_CONTROL_V4_LIVE_FLUSH_MS", "500")
    os.environ.setdefault("PYTHONIOENCODING", "utf-8")
    sys.path.insert(0, str(SRC))

    from PySide6.QtWidgets import QApplication, QLabel, QPushButton
    from trading_system.mission_control.window import MissionControlWindow

    app = QApplication.instance() or QApplication([])
    window = MissionControlWindow(refresh_ms=1500)
    window.resize(1680, 960)
    window.show()

    started_at = iso_now()
    started_monotonic = time.monotonic()
    initial_strategy_event_count = count_lines(STRATEGY_EVENTS_PATH)
    initial_shadow_sample_count = count_lines(SHADOW_SAMPLES_PATH)
    samples: list[dict[str, Any]] = []
    screenshots: list[str] = []
    errors: list[str] = []

    def capture(name: str) -> None:
        app.processEvents()
        path = screenshot_dir / f"{name}.png"
        if window.grab().save(str(path)):
            screenshots.append(str(path))

    def sample(label: str) -> None:
        app.processEvents()
        try:
            window.refresh()
            app.processEvents()
        except Exception:
            errors.append(traceback.format_exc())
        health: dict[str, Any] = {}
        replay: dict[str, Any] = {}
        try:
            health = http_json(gateway_url + "/health")
        except Exception as exc:
            health = {"error": str(exc)}
        try:
            replay = http_json(gateway_url + "/replay", timeout=8.0)
        except Exception as exc:
            replay = {"error": str(exc)}
        try:
            snap = window.live_observation.snapshot()
            client_diag = window.live_observation.bridge.client.diagnostics_snapshot()
            cache_diag = snap.diagnostics.cache
            session = {
                "enabled": snap.enabled,
                "started": snap.started,
                "source_label": snap.source_status.label,
                "source_ok": snap.source_status.ok,
                "source_message": snap.source_status.message,
                "connection_state": snap.connection_state,
                "degraded": snap.degraded,
                "cache_size": cache_diag.cache_size,
                "live_ingested": cache_diag.live_ingested,
                "replay_ingested": cache_diag.replay_ingested,
                "local_file_ingested": cache_diag.local_file_ingested,
                "client_state": client_diag.state.value,
                "client_connected": client_diag.connected,
                "client_subscribed": client_diag.subscribed,
                "client_received_count": client_diag.received_count,
                "client_normalized_count": client_diag.normalized_count,
                "client_malformed_count": client_diag.malformed_count,
                "client_unknown_count": client_diag.unknown_count,
                "client_heartbeat_sent_count": client_diag.heartbeat_sent_count,
                "client_pong_received_count": client_diag.pong_received_count,
                "client_stale_count": client_diag.stale_count,
                "client_reconnect_count": client_diag.reconnect_count,
                "client_reconnect_attempts": client_diag.reconnect_attempts,
                "client_last_event_type": client_diag.last_event_type,
                "client_last_error": client_diag.last_error,
                "client_degraded_reason": client_diag.degraded_reason,
            }
        except Exception:
            session = {"snapshot_error": traceback.format_exc()}
        labels = [item.text() for item in window.findChildren(QLabel)]
        buttons = [item.text() for item in window.findChildren(QPushButton)]
        replay_events = replay.get("events") if isinstance(replay.get("events"), list) else []
        samples.append(
            {
                "label": label,
                "sampled_at": iso_now(),
                "elapsed_seconds": round(time.monotonic() - started_monotonic, 3),
                "runtime_state": read_json(STATE_PATH),
                "strategy_event_count": count_lines(STRATEGY_EVENTS_PATH),
                "shadow_sample_count": count_lines(SHADOW_SAMPLES_PATH),
                "gateway_health": health,
                "gateway_replay_count": len(replay_events),
                "gateway_replay_event_types": event_type_counts(replay_events),
                "live_session": session,
                "ui_label_count": len(labels),
                "ui_button_count": len(buttons),
                "ui_forbidden_buttons": buttons,
                "ui_source_label_mentions": [text for text in labels if "V4_" in text or "DEGRADED" in text or "MISSING" in text][:20],
                "ui_sample_labels": labels[:20],
            }
        )

    try:
        sample("start")
        capture("start")
        next_sample = time.monotonic() + args.sample_seconds
        midpoint_captured = False
        deadline = started_monotonic + args.run_seconds
        while time.monotonic() < deadline:
            app.processEvents()
            now = time.monotonic()
            if not midpoint_captured and now - started_monotonic >= args.run_seconds / 2:
                capture("midpoint")
                midpoint_captured = True
            if now >= next_sample:
                sample(f"t+{int(now - started_monotonic)}s")
                next_sample += args.sample_seconds
            time.sleep(0.1)
        sample("end")
        capture("end")
    finally:
        window.close()
        app.quit()

    ended_at = iso_now()
    final_strategy_event_count = count_lines(STRATEGY_EVENTS_PATH)
    final_shadow_sample_count = count_lines(SHADOW_SAMPLES_PATH)
    source_labels = [sample.get("live_session", {}).get("source_label") for sample in samples]
    connection_states = [sample.get("live_session", {}).get("connection_state") for sample in samples]
    forbidden_button_samples = [sample for sample in samples if sample.get("ui_button_count")]
    degraded_samples = [sample for sample in samples if sample.get("live_session", {}).get("degraded")]
    event_growth = final_strategy_event_count - initial_strategy_event_count
    shadow_growth = final_shadow_sample_count - initial_shadow_sample_count
    decision = "PASS_SIM2_READ_ONLY_OBSERVATION"
    if errors or forbidden_button_samples or event_growth <= 0:
        decision = "REVIEW_SIM2_READ_ONLY_OBSERVATION"

    result = {
        "decision": decision,
        "started_at": started_at,
        "ended_at": ended_at,
        "run_seconds_requested": args.run_seconds,
        "run_seconds_actual": round(time.monotonic() - started_monotonic, 3),
        "gateway_url": gateway_url,
        "safety": {
            "sampling_mode": state.get("sampling_mode"),
            "simulated_trading": state.get("simulated_trading"),
            "shadow_mode": state.get("shadow_mode"),
            "evolution_shadow_only": state.get("evolution_shadow_only"),
            "live_execution": state.get("live_execution", False),
            "approved_for_live": state.get("approved_for_live", False),
            "notes": safety_notes,
        },
        "strategy_runtime": {
            "pid": state.get("child_pid"),
            "started_at": state.get("started_at"),
            "status": state.get("status"),
            "strategy_profile": state.get("strategy_profile"),
            "events_path": str(STRATEGY_EVENTS_PATH),
            "shadow_samples_path": str(SHADOW_SAMPLES_PATH),
            "strategy_events_initial": initial_strategy_event_count,
            "strategy_events_final": final_strategy_event_count,
            "strategy_events_growth": event_growth,
            "shadow_samples_initial": initial_shadow_sample_count,
            "shadow_samples_final": final_shadow_sample_count,
            "shadow_samples_growth": shadow_growth,
        },
        "ui": {
            "screenshots": screenshots,
            "source_labels_seen": sorted({str(item) for item in source_labels if item}),
            "connection_states_seen": sorted({str(item) for item in connection_states if item}),
            "forbidden_button_sample_count": len(forbidden_button_samples),
            "degraded_sample_count": len(degraded_samples),
        },
        "samples": samples,
        "errors": errors,
    }

    json_path = report_dir / "sim2-observation-report.json"
    md_path = report_dir / "sim2-observation-report.md"
    json_path.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")

    lines = [
        "# SIM-2 Live Mission Control Read-Only Observation",
        "",
        f"Decision: {decision}",
        f"Started: {started_at}",
        f"Ended: {ended_at}",
        f"Requested seconds: {args.run_seconds}",
        f"Actual seconds: {result['run_seconds_actual']}",
        "",
        "## Safety",
        "",
        f"- sampling_mode: {state.get('sampling_mode')}",
        f"- simulated_trading: {state.get('simulated_trading')}",
        f"- shadow_mode: {state.get('shadow_mode')}",
        f"- evolution_shadow_only: {state.get('evolution_shadow_only')}",
        f"- live_execution: {state.get('live_execution', False)}",
        f"- approved_for_live: {state.get('approved_for_live', False)}",
        f"- notes: {'; '.join(safety_notes)}",
        "",
        "## Results",
        "",
        f"- strategy event growth: {event_growth}",
        f"- shadow sample growth: {shadow_growth}",
        f"- source labels seen: {', '.join(result['ui']['source_labels_seen'])}",
        f"- connection states seen: {', '.join(result['ui']['connection_states_seen'])}",
        f"- forbidden button samples: {len(forbidden_button_samples)}",
        f"- degraded samples: {len(degraded_samples)}",
        f"- screenshots: {len(screenshots)}",
        "",
        "## Screenshots",
        "",
    ]
    for screenshot in screenshots:
        lines.append(f"- {screenshot}")
    lines.extend(["", "## Notes", ""])
    lines.append("- This observer sends only read-only WebSocket SUBSCRIBE/PING messages and GET /health + GET /replay probes.")
    lines.append("- It does not call /execute, /orders, /trade, or POST /events.")
    md_path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    print(json.dumps({"decision": decision, "report": str(md_path), "json": str(json_path)}, ensure_ascii=False, indent=2))
    return 0 if decision.startswith("PASS") or decision.startswith("REVIEW") else 1


if __name__ == "__main__":
    raise SystemExit(main())
