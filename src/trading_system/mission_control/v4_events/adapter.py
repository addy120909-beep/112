from __future__ import annotations

import os
import time
from pathlib import Path

from trading_system.mission_control.v4_events.event_cache import LocalEventFileReader, V4EventCache
from trading_system.mission_control.v4_events.normalizer import normalize_events
from trading_system.mission_control.v4_events.replay_client import ReplayClient
from trading_system.mission_control.v4_events.source_status import cached_fallback, local_file_ok, missing, replay_ok
from trading_system.mission_control.v4_events.types import (
    SOURCE_LOCAL_EVENT_FILE,
    SOURCE_V4_REPLAY_EVENT,
    V4MissionOverlay,
)
from trading_system.mission_control.v4_events.view_mapper import map_events_to_overlay


class V4ReplayAdapter:
    """Read-only V4 replay overlay for the PySide Mission Control UI.

    This class intentionally has no POST, WebSocket, OKX, Trade Engine, strategy
    mutation, or command-emission methods.
    """

    def __init__(
        self,
        project_root: Path | None = None,
        client: ReplayClient | None = None,
        ttl_seconds: float | None = None,
    ) -> None:
        self.project_root = project_root or Path(__file__).resolve().parents[4]
        self.client = client or ReplayClient()
        self.cache = V4EventCache()
        self.local_files = LocalEventFileReader(self.project_root)
        self.ttl_seconds = ttl_seconds if ttl_seconds is not None else _float_env("MISSION_CONTROL_V4_REPLAY_TTL_SECONDS", 3.0)
        self._last_attempt_at = 0.0
        self._last_overlay: V4MissionOverlay | None = None

    def overlay(self) -> V4MissionOverlay:
        now = time.monotonic()
        if self._last_overlay is not None and now - self._last_attempt_at < self.ttl_seconds:
            return self._last_overlay
        self._last_attempt_at = now

        try:
            result = self.client.fetch()
            events = normalize_events(result.events, SOURCE_V4_REPLAY_EVENT)
            if events:
                overlay = map_events_to_overlay(events, replay_ok(result.endpoint, len(events)))
                self._last_overlay = self.cache.update(overlay)
                return self._last_overlay
            failure_reason = "V4 replay returned zero events"
        except Exception as exc:
            failure_reason = str(exc)

        cached = self.cache.cached(cached_fallback(self.cache.event_count(), failure_reason))
        if cached is not None:
            self._last_overlay = cached
            return cached

        local = self.local_files.load()
        if local.events and local.file_path is not None:
            events = normalize_events(local.events, SOURCE_LOCAL_EVENT_FILE)
            if events:
                overlay = map_events_to_overlay(
                    events,
                    local_file_ok(str(local.file_path), len(events), failure_reason),
                )
                self._last_overlay = self.cache.update(overlay)
                return self._last_overlay

        self._last_overlay = map_events_to_overlay([], missing(f"{failure_reason}; no local V4 audit events found."))
        return self._last_overlay


def _float_env(name: str, default: float) -> float:
    try:
        return float(os.getenv(name, str(default)))
    except ValueError:
        return default
