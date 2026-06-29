from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from trading_system.dashboard.schemas import LogEntry, LogsResponse
from trading_system.dashboard.time_utils import utc_now


class LogReader:
    def __init__(self, logs_dir: Path) -> None:
        self.logs_dir = logs_dir

    def read_recent(self, limit: int = 100, level: str | None = None) -> LogsResponse:
        try:
            entries: list[LogEntry] = []
            for path in self._latest_log_files():
                entries.extend(self._read_jsonl(path))
            if level:
                normalized = level.lower()
                entries = [entry for entry in entries if entry.level.lower() == normalized]
            entries = sorted(entries, key=lambda item: item.timestamp)[-limit:]
            return LogsResponse(
                status="ok",
                logs=entries,
                count=len(entries),
                updated_at=utc_now(),
            )
        except Exception as exc:
            return LogsResponse(
                status="error",
                logs=[],
                count=0,
                updated_at=utc_now(),
                message=str(exc),
            )

    def _latest_log_files(self) -> list[Path]:
        if not self.logs_dir.exists():
            return []
        files = [
            *self.logs_dir.glob("execution_events_*.jsonl"),
            *self.logs_dir.glob("execution_errors_*.jsonl"),
        ]
        return sorted(files, key=lambda path: path.stat().st_mtime)[-8:]

    def _read_jsonl(self, path: Path) -> list[LogEntry]:
        entries: list[LogEntry] = []
        is_error_file = "error" in path.name
        with path.open("r", encoding="utf-8") as file:
            for line in file:
                line = line.strip()
                if not line:
                    continue
                payload = json.loads(line)
                entries.append(self._normalize(payload, is_error_file))
        return entries

    def _normalize(self, payload: dict[str, Any], is_error_file: bool) -> LogEntry:
        event = str(payload.get("event", "unknown"))
        timestamp = str(payload.get("ts", payload.get("timestamp", "")) or utc_now())
        level = "error" if is_error_file or "error" in event.lower() else "info"
        message = str(payload.get("message", payload.get("error", "")) or "")
        visible_payload = dict(payload)
        visible_payload.pop("ts", None)
        visible_payload.pop("timestamp", None)
        return LogEntry(
            timestamp=timestamp,
            level=level,
            event=event,
            message=message,
            payload=visible_payload,
        )

