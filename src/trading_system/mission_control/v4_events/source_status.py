from __future__ import annotations

from datetime import datetime

from trading_system.mission_control.v4_events.types import (
    SOURCE_FALLBACK,
    SOURCE_LOCAL_EVENT_FILE,
    SOURCE_MISSING,
    SOURCE_V4_REPLAY_EVENT,
    V4SourceStatus,
)


def now_iso() -> str:
    return datetime.now().isoformat(timespec="seconds")


def replay_ok(endpoint: str, event_count: int) -> V4SourceStatus:
    return V4SourceStatus(
        label=SOURCE_V4_REPLAY_EVENT,
        ok=True,
        message=f"V4 replay fetched {event_count} events.",
        event_count=event_count,
        fetched_at=now_iso(),
        endpoint=endpoint,
    )


def local_file_ok(file_path: str, event_count: int, reason: str) -> V4SourceStatus:
    return V4SourceStatus(
        label=SOURCE_LOCAL_EVENT_FILE,
        ok=True,
        message=f"{reason}; loaded {event_count} local audit events.",
        event_count=event_count,
        fetched_at=now_iso(),
        file_path=file_path,
    )


def cached_fallback(event_count: int, reason: str) -> V4SourceStatus:
    return V4SourceStatus(
        label=SOURCE_FALLBACK,
        ok=False,
        message=f"{reason}; using cached read-only V4 overlay.",
        event_count=event_count,
        fetched_at=now_iso(),
    )


def missing(reason: str) -> V4SourceStatus:
    return V4SourceStatus(
        label=SOURCE_MISSING,
        ok=False,
        message=reason,
        fetched_at=now_iso(),
    )
