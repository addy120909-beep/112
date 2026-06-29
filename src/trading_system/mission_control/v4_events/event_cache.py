from __future__ import annotations

import json
from collections import Counter
from dataclasses import dataclass
from datetime import datetime, timezone
from hashlib import sha256
from pathlib import Path
from typing import Any

from trading_system.mission_control.v4_events.types import (
    SOURCE_DEGRADED_CACHED,
    SOURCE_LOCAL_EVENT_FILE,
    SOURCE_V4_LIVE_WS_EVENT,
    SOURCE_V4_REPLAY_EVENT,
    V4EventRecord,
    V4MissionOverlay,
    V4SourceStatus,
)


@dataclass(frozen=True)
class LocalEventFileResult:
    events: list[dict[str, Any]]
    file_path: Path | None


class V4EventCache:
    def __init__(self) -> None:
        self._overlay: V4MissionOverlay | None = None

    def update(self, overlay: V4MissionOverlay) -> V4MissionOverlay:
        if overlay.has_events:
            self._overlay = _dedupe_overlay(overlay)
            return self._overlay
        return overlay

    def event_count(self) -> int:
        return len(self._overlay.events) if self._overlay is not None else 0

    def cached(self, status: V4SourceStatus) -> V4MissionOverlay | None:
        if self._overlay is None:
            return None
        return V4MissionOverlay(
            source_status=status,
            events=self._overlay.events,
            narrative=self._overlay.narrative,
            timeline=self._overlay.timeline,
            episodes=self._overlay.episodes,
            counterfactual=self._overlay.counterfactual,
            council=self._overlay.council,
            learning=self._overlay.learning,
        )


@dataclass(frozen=True)
class LiveEventCacheSnapshot:
    source_status: V4SourceStatus
    events: list[V4EventRecord]
    diagnostics: "LiveEventCacheDiagnostics"
    max_events: int

    @property
    def replay_count(self) -> int:
        return self.diagnostics.source_distribution.get(SOURCE_V4_REPLAY_EVENT, 0)

    @property
    def live_count(self) -> int:
        return self.diagnostics.source_distribution.get(SOURCE_V4_LIVE_WS_EVENT, 0)

    @property
    def deduped_count(self) -> int:
        return self.diagnostics.deduped_count


@dataclass(frozen=True)
class LiveEventCacheDiagnostics:
    cache_size: int
    max_events: int
    total_ingested: int
    live_ingested: int
    replay_ingested: int
    local_file_ingested: int
    deduped_count: int
    conflict_count: int
    malformed_count: int
    unknown_count: int
    execution_audit_count: int
    last_event_type: str
    last_source_label: str
    last_received_at: str
    source_distribution: dict[str, int]
    type_distribution: dict[str, int]


class V4LiveEventCache:
    def __init__(self, max_events: int = 1000) -> None:
        self.max_events = max(1, int(max_events))
        self._events_by_key: dict[str, V4EventRecord] = {}
        self._order: list[str] = []
        self._total_ingested = 0
        self._live_ingested = 0
        self._replay_ingested = 0
        self._local_file_ingested = 0
        self._deduped_count = 0
        self._conflict_count = 0
        self._malformed_count = 0
        self._unknown_count = 0
        self._execution_audit_count = 0
        self._last_event_type = ""
        self._last_source_label = SOURCE_V4_REPLAY_EVENT
        self._last_received_at = ""

    def merge_replay(self, events: list[V4EventRecord], received_at: str | None = None) -> LiveEventCacheSnapshot:
        self._merge(events, preferred_source_label=SOURCE_V4_REPLAY_EVENT, replace_existing=False, received_at=received_at)
        self._last_source_label = SOURCE_V4_REPLAY_EVENT
        return self.snapshot(_status(SOURCE_V4_REPLAY_EVENT, "V4 replay cache merged", self.event_count()))

    def merge_live(self, events: list[V4EventRecord], received_at: str | None = None) -> LiveEventCacheSnapshot:
        self._merge(events, preferred_source_label=SOURCE_V4_LIVE_WS_EVENT, replace_existing=True, received_at=received_at)
        self._last_source_label = SOURCE_V4_LIVE_WS_EVENT
        return self.snapshot(_status(SOURCE_V4_LIVE_WS_EVENT, "V4 live WebSocket cache merged", self.event_count()))

    def merge_local_file(self, events: list[V4EventRecord], received_at: str | None = None) -> LiveEventCacheSnapshot:
        self._merge(events, preferred_source_label=SOURCE_LOCAL_EVENT_FILE, replace_existing=False, received_at=received_at)
        self._last_source_label = SOURCE_LOCAL_EVENT_FILE
        return self.snapshot(_status(SOURCE_LOCAL_EVENT_FILE, "V4 local event file cache merged", self.event_count()))

    def record_malformed(self, message: str = "malformed event rejected") -> None:
        self._malformed_count += 1
        self._last_source_label = self._last_source_label or SOURCE_DEGRADED_CACHED
        self._last_received_at = _utc_now_iso()

    def degraded_snapshot(self, message: str = "V4 live WebSocket degraded; using cached read-only events") -> LiveEventCacheSnapshot:
        return self.snapshot(_status(SOURCE_DEGRADED_CACHED, message, self.event_count(), ok=False))

    def snapshot(self, source_status: V4SourceStatus | None = None) -> LiveEventCacheSnapshot:
        events = [self._events_by_key[key] for key in self._order if key in self._events_by_key]
        status = source_status or _status(self._last_source_label, "V4 live event cache snapshot", len(events))
        return LiveEventCacheSnapshot(
            source_status=status,
            events=events,
            diagnostics=self.diagnostics_snapshot(),
            max_events=self.max_events,
        )

    def diagnostics_snapshot(self) -> LiveEventCacheDiagnostics:
        events = [self._events_by_key[key] for key in self._order if key in self._events_by_key]
        return LiveEventCacheDiagnostics(
            cache_size=len(events),
            max_events=self.max_events,
            total_ingested=self._total_ingested,
            live_ingested=self._live_ingested,
            replay_ingested=self._replay_ingested,
            local_file_ingested=self._local_file_ingested,
            deduped_count=self._deduped_count,
            conflict_count=self._conflict_count,
            malformed_count=self._malformed_count,
            unknown_count=self._unknown_count,
            execution_audit_count=self._execution_audit_count,
            last_event_type=self._last_event_type,
            last_source_label=self._last_source_label,
            last_received_at=self._last_received_at,
            source_distribution=dict(Counter(event.source_label for event in events)),
            type_distribution=dict(Counter(event.event_type for event in events)),
        )

    def event_count(self) -> int:
        return len(self._order)

    def _merge(
        self,
        events: list[V4EventRecord],
        preferred_source_label: str,
        replace_existing: bool,
        received_at: str | None = None,
    ) -> None:
        for event in events:
            received = received_at or _utc_now_iso()
            normalized_event = _normalize_cache_event(event, preferred_source_label, received)
            key = _event_key(normalized_event)
            self._total_ingested += 1
            self._increment_source_count(preferred_source_label)
            self._record_event_diagnostics(normalized_event, preferred_source_label, received)
            if key in self._events_by_key:
                self._deduped_count += 1
                existing = self._events_by_key[key]
                if existing.payload != normalized_event.payload:
                    self._conflict_count += 1
                if replace_existing:
                    self._events_by_key[key] = normalized_event
                continue
            self._events_by_key[key] = normalized_event
            self._order.append(key)
        self._trim_oldest()

    def _increment_source_count(self, source_label: str) -> None:
        if source_label == SOURCE_V4_LIVE_WS_EVENT:
            self._live_ingested += 1
        elif source_label == SOURCE_V4_REPLAY_EVENT:
            self._replay_ingested += 1
        elif source_label == SOURCE_LOCAL_EVENT_FILE:
            self._local_file_ingested += 1

    def _record_event_diagnostics(self, event: V4EventRecord, source_label: str, received_at: str) -> None:
        self._last_event_type = event.event_type
        self._last_source_label = source_label
        self._last_received_at = received_at
        if event.event_type == "UNKNOWN_EVENT":
            self._unknown_count += 1
        if event.event_type in {"EXECUTION_CANDIDATE", "EXECUTION_INTENT"}:
            self._execution_audit_count += 1

    def _trim_oldest(self) -> None:
        while len(self._order) > self.max_events:
            oldest = self._order.pop(0)
            self._events_by_key.pop(oldest, None)


class LocalEventFileReader:
    def __init__(self, project_root: Path) -> None:
        self.project_root = project_root

    def load(self, limit: int = 80) -> LocalEventFileResult:
        candidates = self._candidate_files()
        if not candidates:
            return LocalEventFileResult(events=[], file_path=None)
        path = max(candidates, key=lambda item: item.stat().st_mtime)
        return LocalEventFileResult(events=_read_jsonl_tail(path, limit), file_path=path)

    def _candidate_files(self) -> list[Path]:
        patterns = [
            "reports/council_execution/stage1_replay_*/dry_run_intents.jsonl",
            "reports/council_execution/stage1_replay_*/rejected_intents.jsonl",
            "backend/reports/council_execution/stage1_replay_*/dry_run_intents.jsonl",
            "backend/reports/council_execution/stage1_replay_*/rejected_intents.jsonl",
        ]
        files: list[Path] = []
        for pattern in patterns:
            files.extend(path for path in self.project_root.glob(pattern) if path.is_file())
        return files


def _read_jsonl_tail(path: Path, limit: int) -> list[dict[str, Any]]:
    lines = _tail_lines(path, max(1, limit))
    events: list[dict[str, Any]] = []
    for line in lines:
        try:
            item = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(item, dict):
            events.append(item)
    return events


def _tail_lines(path: Path, limit: int) -> list[str]:
    if limit <= 0 or not path.exists():
        return []
    block_size = 8192
    data = b""
    with path.open("rb") as handle:
        handle.seek(0, 2)
        position = handle.tell()
        while position > 0 and data.count(b"\n") <= limit:
            read_size = min(block_size, position)
            position -= read_size
            handle.seek(position)
            data = handle.read(read_size) + data
    return [line.decode("utf-8", errors="replace") for line in data.splitlines()[-limit:]]


def _dedupe_overlay(overlay: V4MissionOverlay) -> V4MissionOverlay:
    seen: set[str] = set()
    deduped = []
    for event in overlay.events:
        key = event.event_id or f"{event.timestamp}:{event.event_type}:{event.source}:{event.payload}"
        if key in seen:
            continue
        seen.add(key)
        deduped.append(event)
    if len(deduped) == len(overlay.events):
        return overlay
    return V4MissionOverlay(
        source_status=overlay.source_status,
        events=deduped,
        narrative=overlay.narrative,
        timeline=overlay.timeline,
        episodes=overlay.episodes,
        counterfactual=overlay.counterfactual,
        council=overlay.council,
        learning=overlay.learning,
    )


def _event_key(event: V4EventRecord) -> str:
    return event.event_id or f"{event.timestamp}:{event.event_type}:{event.source}:{event.payload}"


def _with_source_label(event: V4EventRecord, source_label: str) -> V4EventRecord:
    if event.source_label == source_label:
        return event
    return V4EventRecord(
        event_id=event.event_id,
        timestamp=event.timestamp,
        event_type=event.event_type,
        source=event.source,
        payload=event.payload,
        source_label=source_label,
    )


def _normalize_cache_event(event: V4EventRecord, source_label: str, received_at: str) -> V4EventRecord:
    event_id = event.event_id or _stable_local_event_id(event)
    timestamp = event.timestamp if _valid_timestamp(event.timestamp) else received_at
    return V4EventRecord(
        event_id=event_id,
        timestamp=timestamp,
        event_type=event.event_type or "UNKNOWN_EVENT",
        source=event.source or "unknown",
        payload=event.payload,
        source_label=source_label,
    )


def _stable_local_event_id(event: V4EventRecord) -> str:
    payload = json.dumps(event.payload, sort_keys=True, ensure_ascii=False, default=str)
    digest = sha256(f"{event.timestamp}|{event.event_type}|{event.source}|{payload}".encode("utf-8")).hexdigest()[:16]
    return f"local:{digest}"


def _valid_timestamp(value: str) -> bool:
    if not value:
        return False
    try:
        datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return False
    return True


def _utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def _status(label: str, message: str, event_count: int, ok: bool = True) -> V4SourceStatus:
    return V4SourceStatus(label=label, ok=ok, message=message, event_count=event_count)
