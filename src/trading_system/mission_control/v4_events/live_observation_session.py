from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from trading_system.mission_control.v4_events.event_cache import LiveEventCacheSnapshot, LocalEventFileReader
from trading_system.mission_control.v4_events.live_event_cache_bridge import (
    LiveEventCacheBridgeDiagnostics,
    ReadOnlyLiveEventCacheBridge,
)
from trading_system.mission_control.v4_events.live_ws_types import LiveWsConfig, LiveWsConnectionState, utc_now_iso
from trading_system.mission_control.v4_events.normalizer import normalize_events
from trading_system.mission_control.v4_events.source_status import missing
from trading_system.mission_control.v4_events.types import (
    SOURCE_CONNECTING,
    SOURCE_DISCONNECTED,
    SOURCE_ERROR,
    SOURCE_LOCAL_EVENT_FILE,
    SOURCE_MISSING,
    SOURCE_RECONNECTING,
    SOURCE_STALE,
    SOURCE_V4_LIVE_WS_EVENT,
    V4MissionOverlay,
    V4SourceStatus,
)
from trading_system.mission_control.v4_events.view_mapper import map_events_to_overlay


@dataclass(frozen=True)
class LiveObservationSnapshot:
    enabled: bool
    started: bool
    source_status: V4SourceStatus
    connection_state: str
    degraded: bool
    cache_snapshot: LiveEventCacheSnapshot | None
    diagnostics: LiveEventCacheBridgeDiagnostics
    overlay: V4MissionOverlay


class ReadOnlyV4LiveObservationSession:
    """Read-only Stage 2C lifecycle wrapper for V4 live observation.

    This session has no mutation, execution, approval, OKX, Trade Engine, or
    POST/write-back API. It only starts the Stage 2B bridge when explicitly
    enabled and exposes cache snapshots for the Mission Control overlay.
    """

    def __init__(
        self,
        config: LiveWsConfig | None = None,
        bridge: ReadOnlyLiveEventCacheBridge | None = None,
        project_root: Path | None = None,
    ) -> None:
        self.config = config or LiveWsConfig.from_env()
        self.bridge = bridge or ReadOnlyLiveEventCacheBridge(config=self.config)
        self.project_root = project_root or Path(__file__).resolve().parents[4]
        self.local_files = LocalEventFileReader(self.project_root)
        self._started = False
        self._local_fallback_attempted = False

    @property
    def enabled(self) -> bool:
        return self.config.enabled

    @property
    def started(self) -> bool:
        return self._started

    def start(self) -> None:
        if not self.config.enabled:
            self._started = False
            return
        self._started = True
        self.bridge.start()
        self._load_local_fallback_if_needed()

    def stop(self) -> None:
        try:
            self.bridge.stop()
        finally:
            self._started = False

    def overlay(self) -> V4MissionOverlay:
        return self.snapshot().overlay

    def snapshot(self) -> LiveObservationSnapshot:
        diagnostics = self.bridge.diagnostics_snapshot()
        connection_state = self._connection_state()
        cache_snapshot = self._cache_snapshot_for_state(connection_state)
        if cache_snapshot is not None:
            overlay = map_events_to_overlay(cache_snapshot.events, cache_snapshot.source_status)
            return LiveObservationSnapshot(
                enabled=self.config.enabled,
                started=self._started,
                source_status=cache_snapshot.source_status,
                connection_state=connection_state,
                degraded=cache_snapshot.source_status.ok is False,
                cache_snapshot=cache_snapshot,
                diagnostics=diagnostics,
                overlay=overlay,
            )

        status = self._empty_status(diagnostics, connection_state)
        overlay = map_events_to_overlay([], status)
        return LiveObservationSnapshot(
            enabled=self.config.enabled,
            started=self._started,
            source_status=status,
            connection_state=connection_state,
            degraded=not status.ok,
            cache_snapshot=None,
            diagnostics=diagnostics,
            overlay=overlay,
        )

    def _cache_snapshot_for_state(self, connection_state: str) -> LiveEventCacheSnapshot | None:
        if self.bridge.cache.event_count() <= 0:
            return None
        base = self.bridge.cache.snapshot()
        if base.source_status.label == SOURCE_V4_LIVE_WS_EVENT and connection_state in {
            LiveWsConnectionState.DISCONNECTED.value,
            LiveWsConnectionState.RECONNECTING.value,
            LiveWsConnectionState.DEGRADED.value,
            LiveWsConnectionState.STALE.value,
            LiveWsConnectionState.ERROR.value,
            LiveWsConnectionState.CLOSED.value,
        }:
            return self.bridge.cache.degraded_snapshot(self._degraded_cache_message(connection_state))
        return base

    def _load_local_fallback_if_needed(self) -> None:
        if self._local_fallback_attempted or self.bridge.cache.event_count() > 0:
            return
        diagnostics = self.bridge.diagnostics_snapshot()
        if not diagnostics.replay_initial_sync_failed:
            return
        self._local_fallback_attempted = True
        local = self.local_files.load(limit=min(80, self.config.max_events))
        if not local.events:
            return
        records = normalize_events(local.events, SOURCE_LOCAL_EVENT_FILE)
        if records:
            self.bridge.cache.merge_local_file(records, received_at=utc_now_iso())

    def _connection_state(self) -> str:
        if not self.config.enabled:
            return LiveWsConnectionState.DISABLED.value
        try:
            return self.bridge.client.diagnostics_snapshot().state.value
        except Exception:
            return LiveWsConnectionState.ERROR.value

    def _empty_status(self, diagnostics: LiveEventCacheBridgeDiagnostics, connection_state: str) -> V4SourceStatus:
        if not self.config.enabled:
            return V4SourceStatus(
                label=SOURCE_DISCONNECTED,
                ok=False,
                message="V4 live WebSocket disabled; Stage 1.5 replay adapter remains active.",
                fetched_at=utc_now_iso(),
            )
        if diagnostics.replay_initial_sync_failed:
            return missing(f"{diagnostics.replay_error}; no cached live/replay/local V4 events available.")
        if connection_state in {
            LiveWsConnectionState.CONNECTING.value,
            LiveWsConnectionState.RECONNECTING.value,
            LiveWsConnectionState.STALE.value,
            LiveWsConnectionState.ERROR.value,
        }:
            return V4SourceStatus(
                label=self._source_label_for_connection_state(connection_state),
                ok=False,
                message=f"V4 live observation has no cached events; connection_state={connection_state}.",
                fetched_at=utc_now_iso(),
            )
        return V4SourceStatus(
            label=SOURCE_MISSING,
            ok=False,
            message=f"V4 live observation has no events yet; connection_state={connection_state}.",
            fetched_at=utc_now_iso(),
        )

    def _degraded_cache_message(self, connection_state: str) -> str:
        diagnostics = self.bridge.client.diagnostics_snapshot()
        reason = getattr(diagnostics, "degraded_reason", "") or f"connection_state={connection_state}"
        return f"V4 live WebSocket degraded; using cached read-only events ({reason})."

    def _source_label_for_connection_state(self, connection_state: str) -> str:
        mapping = {
            LiveWsConnectionState.CONNECTING.value: SOURCE_CONNECTING,
            LiveWsConnectionState.RECONNECTING.value: SOURCE_RECONNECTING,
            LiveWsConnectionState.STALE.value: SOURCE_STALE,
            LiveWsConnectionState.ERROR.value: SOURCE_ERROR,
            LiveWsConnectionState.DISCONNECTED.value: SOURCE_DISCONNECTED,
        }
        return mapping.get(connection_state, SOURCE_MISSING)
