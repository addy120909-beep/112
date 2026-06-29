from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from trading_system.mission_control.v4_events.event_cache import LiveEventCacheDiagnostics, V4LiveEventCache
from trading_system.mission_control.v4_events.live_ws_client import ReadOnlyV4LiveWebSocketClient
from trading_system.mission_control.v4_events.live_ws_types import LiveWsConfig, utc_now_iso
from trading_system.mission_control.v4_events.normalizer import normalize_event, normalize_events
from trading_system.mission_control.v4_events.replay_client import ReplayClient
from trading_system.mission_control.v4_events.types import SOURCE_V4_LIVE_WS_EVENT, SOURCE_V4_REPLAY_EVENT, V4EventRecord


@dataclass(frozen=True)
class LiveEventCacheBridgeDiagnostics:
    enabled: bool
    started: bool
    replay_initial_sync_attempted: bool
    replay_initial_sync_failed: bool
    replay_error: str
    cache: LiveEventCacheDiagnostics


class ReadOnlyLiveEventCacheBridge:
    def __init__(
        self,
        config: LiveWsConfig | None = None,
        cache: V4LiveEventCache | None = None,
        client: ReadOnlyV4LiveWebSocketClient | None = None,
        replay_client: ReplayClient | None = None,
        initial_replay_sync: bool = True,
    ) -> None:
        self.config = config or LiveWsConfig.from_env()
        self.cache = cache or V4LiveEventCache(max_events=self.config.max_events)
        self.replay_client = replay_client
        self.initial_replay_sync = initial_replay_sync
        self.client = client or ReadOnlyV4LiveWebSocketClient(config=self.config, event_cache=self.cache)
        self._started = False
        self._replay_initial_sync_attempted = False
        self._replay_initial_sync_failed = False
        self._replay_error = ""
        self._last_reconnect_resync_count = 0
        if hasattr(self.client, "state_changed"):
            self.client.state_changed.connect(self._on_client_state_changed)

    def start(self) -> None:
        if not self.config.enabled:
            self._started = False
            return
        self._started = True
        if self.initial_replay_sync:
            self.initial_sync_replay()
        self.client.connect()

    def stop(self) -> None:
        self.client.close()
        self._started = False

    def initial_sync_replay(self) -> None:
        self._replay_initial_sync_attempted = True
        client = self.replay_client or ReplayClient(endpoint=self.config.replay_url)
        try:
            result = client.fetch()
        except Exception as exc:
            self._replay_initial_sync_failed = True
            self._replay_error = str(exc)
            return
        records = normalize_events(result.events, SOURCE_V4_REPLAY_EVENT)
        self.cache.merge_replay(records, received_at=utc_now_iso())

    def resync_replay_after_reconnect(self) -> None:
        if not self.config.replay_resync_on_reconnect:
            return
        self.initial_sync_replay()

    def _on_client_state_changed(self, state: str) -> None:
        if state != "SUBSCRIBED" or not self.config.replay_resync_on_reconnect:
            return
        try:
            reconnect_count = self.client.diagnostics_snapshot().reconnect_count
        except Exception:
            return
        if reconnect_count <= self._last_reconnect_resync_count:
            return
        self._last_reconnect_resync_count = reconnect_count
        self.resync_replay_after_reconnect()

    def accept_live_event(self, raw_event: dict[str, Any]) -> None:
        record = normalize_event(raw_event, SOURCE_V4_LIVE_WS_EVENT)
        if record is None:
            self.cache.record_malformed("malformed live event rejected")
            return
        self.accept_normalized_live_events([record])

    def accept_normalized_live_events(self, records: list[V4EventRecord]) -> None:
        self.cache.merge_live(records, received_at=utc_now_iso())

    def diagnostics_snapshot(self) -> LiveEventCacheBridgeDiagnostics:
        return LiveEventCacheBridgeDiagnostics(
            enabled=self.config.enabled,
            started=self._started,
            replay_initial_sync_attempted=self._replay_initial_sync_attempted,
            replay_initial_sync_failed=self._replay_initial_sync_failed,
            replay_error=self._replay_error,
            cache=self.cache.diagnostics_snapshot(),
        )
