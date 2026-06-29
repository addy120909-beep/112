from __future__ import annotations

import json
import random
from collections import deque
from datetime import datetime, timezone
from typing import Any, Callable

from PySide6.QtCore import QObject, QTimer, QUrl, Signal
from PySide6.QtWebSockets import QWebSocket

from trading_system.mission_control.v4_events.live_ws_policy import build_subscribe_message, validate_outbound_message
from trading_system.mission_control.v4_events.live_ws_types import (
    LiveWsConfig,
    LiveWsConnectionState,
    LiveWsDiagnostics,
    LiveWsSourceLabel,
    utc_now_iso,
)
from trading_system.mission_control.v4_events.event_cache import V4LiveEventCache
from trading_system.mission_control.v4_events.normalizer import normalize_event, normalize_events
from trading_system.mission_control.v4_events.types import V4EventRecord


SocketFactory = Callable[[], QWebSocket]
TimerFactory = Callable[[], Any]


class ReadOnlyV4LiveWebSocketClient(QObject):
    state_changed = Signal(str)
    event_received = Signal(object)
    diagnostic_updated = Signal(object)
    error_reported = Signal(str)

    def __init__(
        self,
        config: LiveWsConfig | None = None,
        socket_factory: SocketFactory | None = None,
        timer_factory: TimerFactory | None = None,
        event_cache: V4LiveEventCache | None = None,
        parent: QObject | None = None,
    ) -> None:
        super().__init__(parent)
        self.config = config or LiveWsConfig.from_env()
        self._socket_factory = socket_factory or QWebSocket
        self._timer_factory = timer_factory or self._new_qtimer
        self._event_cache = event_cache
        self._socket: QWebSocket | None = None
        self._state = LiveWsConnectionState.DISABLED if not self.config.enabled else LiveWsConnectionState.DISCONNECTED
        self._source_label = LiveWsSourceLabel.DISCONNECTED if self.config.enabled else LiveWsSourceLabel.DISCONNECTED
        self._closed = False
        self._connected = False
        self._subscribed = False
        self._received_count = 0
        self._normalized_count = 0
        self._malformed_count = 0
        self._unknown_count = 0
        self._heartbeat_sent_count = 0
        self._pong_received_count = 0
        self._stale_count = 0
        self._reconnect_count = 0
        self._reconnect_attempts = 0
        self._last_event_type = ""
        self._last_error = ""
        self._last_connected_at = ""
        self._last_disconnected_at = ""
        self._last_received_at = ""
        self._last_seen_at = ""
        self._degraded_reason = ""
        self._events: deque[V4EventRecord] = deque(maxlen=max(1, self.config.max_events))
        self._heartbeat_timer: Any | None = None
        self._reconnect_timer: Any | None = None

    @property
    def state(self) -> LiveWsConnectionState:
        return self._state

    def connect(self) -> None:
        if not self.config.enabled:
            self._set_state(LiveWsConnectionState.DISABLED)
            return
        self._closed = False
        if self._socket is None:
            self._socket = self._socket_factory()
            self._wire_socket(self._socket)
        self._set_state(LiveWsConnectionState.CONNECTING)
        self._socket.open(QUrl(self.config.ws_url))

    def close(self) -> None:
        self._closed = True
        self._stop_heartbeat()
        self._stop_reconnect_timer()
        if self._socket is not None:
            try:
                self._socket.close()
            except RuntimeError as exc:
                self._record_error(f"websocket close failed: {exc}")
        self._connected = False
        self._subscribed = False
        self._set_state(LiveWsConnectionState.CLOSED)

    def diagnostics_snapshot(self) -> LiveWsDiagnostics:
        return LiveWsDiagnostics(
            state=self._state,
            source_label=self._source_label,
            enabled=self.config.enabled,
            ws_url=self.config.ws_url,
            channels=tuple(self.config.channels),
            connected=self._connected,
            subscribed=self._subscribed,
            reconnect_attempts=self._reconnect_attempts,
            received_count=self._received_count,
            normalized_count=self._normalized_count,
            malformed_count=self._malformed_count,
            unknown_count=self._unknown_count,
            heartbeat_sent_count=self._heartbeat_sent_count,
            pong_received_count=self._pong_received_count,
            stale_count=self._stale_count,
            reconnect_count=self._reconnect_count,
            last_event_type=self._last_event_type,
            last_error=self._last_error,
            last_connected_at=self._last_connected_at,
            last_disconnected_at=self._last_disconnected_at,
            last_received_at=self._last_received_at,
            last_seen_at=self._last_seen_at,
            degraded_reason=self._degraded_reason,
        )

    def recent_events(self) -> tuple[V4EventRecord, ...]:
        return tuple(self._events)

    def cache_snapshot(self) -> object | None:
        if self._event_cache is None:
            return None
        return self._event_cache.snapshot()

    def _wire_socket(self, socket: QWebSocket) -> None:
        socket.connected.connect(self._on_connected)
        socket.disconnected.connect(self._on_disconnected)
        socket.textMessageReceived.connect(self._handle_text_message)
        if hasattr(socket, "errorOccurred"):
            socket.errorOccurred.connect(self._on_socket_error)

    def _on_connected(self) -> None:
        was_reconnecting = self._state == LiveWsConnectionState.RECONNECTING
        self._last_connected_at = utc_now_iso()
        self._last_seen_at = self._last_connected_at
        self._connected = True
        self._subscribed = False
        self._degraded_reason = ""
        self._stop_reconnect_timer()
        if was_reconnecting:
            self._reconnect_count += 1
        self._reconnect_attempts = 0
        self._set_state(LiveWsConnectionState.CONNECTED)
        self._send_subscribe()

    def _on_disconnected(self) -> None:
        self._connected = False
        self._subscribed = False
        self._last_disconnected_at = utc_now_iso()
        self._stop_heartbeat()
        if self._closed or not self.config.enabled:
            self._set_state(LiveWsConnectionState.CLOSED if self._closed else LiveWsConnectionState.DISCONNECTED)
            return
        self._set_state(LiveWsConnectionState.DISCONNECTED)
        self._schedule_reconnect("socket disconnected")

    def _on_socket_error(self, error: object) -> None:
        self._record_error(f"websocket error: {error}")
        self._degraded_reason = self._last_error
        self._set_state(LiveWsConnectionState.ERROR)
        if not self._closed and self.config.enabled:
            self._schedule_reconnect(self._last_error)

    def _send_subscribe(self) -> None:
        self._set_state(LiveWsConnectionState.SUBSCRIBING)
        message = build_subscribe_message(self.config.channels)
        self._send_policy_message(message)
        self._subscribed = True
        self._set_state(LiveWsConnectionState.SUBSCRIBED)
        self._start_heartbeat()

    def _send_policy_message(self, message: dict[str, Any]) -> None:
        validate_outbound_message(message)
        if self._socket is None:
            raise RuntimeError("websocket is not initialized")
        self._socket.sendTextMessage(json.dumps(message, separators=(",", ":")))

    def _handle_text_message(self, text: str) -> None:
        self._received_count += 1
        self._last_received_at = utc_now_iso()
        try:
            data = json.loads(text)
        except json.JSONDecodeError as exc:
            self._malformed_count += 1
            self._record_error(f"malformed inbound JSON: {exc.msg}")
            self._emit_diagnostics()
            return
        self._handle_inbound_payload(data)
        self._emit_diagnostics()

    def _handle_inbound_payload(self, data: Any) -> None:
        if not isinstance(data, dict):
            self._malformed_count += 1
            self._record_error("inbound payload is not an object")
            return
        kind = str(data.get("kind") or "")
        if kind == "event":
            self._normalize_one(data.get("event"))
            return
        if kind in {"hello", "replay"}:
            self._normalize_many(data.get("events"))
            return
        if kind == "subscribed":
            self._subscribed = True
            self._set_state(LiveWsConnectionState.SUBSCRIBED)
            self._start_heartbeat()
            return
        if kind == "pong":
            self._pong_received_count += 1
            self._mark_seen()
            return
        if kind == "error":
            self._record_error(str(data.get("error") or "gateway error"))
            return
        self._normalize_one(data)

    def _normalize_many(self, raw_events: Any) -> None:
        if not isinstance(raw_events, list):
            self._malformed_count += 1
            self._record_error("inbound events payload is not a list")
            return
        for record in normalize_events([item for item in raw_events if isinstance(item, dict)], LiveWsSourceLabel.V4_LIVE_WS_EVENT.value):
            self._accept_record(record)

    def _normalize_one(self, raw_event: Any) -> None:
        if not isinstance(raw_event, dict):
            self._malformed_count += 1
            self._record_error("inbound event is not an object")
            return
        record = normalize_event(raw_event, LiveWsSourceLabel.V4_LIVE_WS_EVENT.value)
        if record is not None:
            self._accept_record(record)

    def _accept_record(self, record: V4EventRecord) -> None:
        self._events.append(record)
        if self._event_cache is not None:
            self._event_cache.merge_live([record])
        self._normalized_count += 1
        self._last_event_type = record.event_type
        if record.event_type == "UNKNOWN_EVENT":
            self._unknown_count += 1
        self._source_label = LiveWsSourceLabel.V4_LIVE_WS_EVENT
        self._degraded_reason = ""
        self._mark_seen()
        self.event_received.emit(record)

    def _set_state(self, state: LiveWsConnectionState) -> None:
        self._state = state
        if state == LiveWsConnectionState.CONNECTING:
            self._source_label = LiveWsSourceLabel.CONNECTING
        elif state == LiveWsConnectionState.RECONNECTING:
            self._source_label = LiveWsSourceLabel.RECONNECTING
        elif state == LiveWsConnectionState.STALE:
            self._source_label = LiveWsSourceLabel.STALE
        elif state == LiveWsConnectionState.DEGRADED:
            self._source_label = LiveWsSourceLabel.DEGRADED_CACHED
        elif state == LiveWsConnectionState.ERROR:
            self._source_label = LiveWsSourceLabel.ERROR
        elif state in {LiveWsConnectionState.DISCONNECTED, LiveWsConnectionState.CLOSED}:
            self._source_label = LiveWsSourceLabel.DISCONNECTED
        self.state_changed.emit(state.value)
        self._emit_diagnostics()

    def _record_error(self, message: str) -> None:
        self._last_error = message
        self.error_reported.emit(message)

    def _emit_diagnostics(self) -> None:
        self.diagnostic_updated.emit(self.diagnostics_snapshot())

    def _new_qtimer(self) -> QTimer:
        return QTimer(self)

    def _start_heartbeat(self) -> None:
        if not self.config.enabled or self._closed:
            return
        if self._heartbeat_timer is None:
            self._heartbeat_timer = self._timer_factory()
            self._connect_timer(self._heartbeat_timer, self._on_heartbeat_tick)
        self._start_timer(self._heartbeat_timer, self.config.ping_interval_ms)

    def _stop_heartbeat(self) -> None:
        if self._heartbeat_timer is not None:
            self._stop_timer(self._heartbeat_timer)

    def _on_heartbeat_tick(self) -> None:
        if self._closed or not self.config.enabled:
            self._stop_heartbeat()
            return
        self._check_staleness()
        if self._state in {LiveWsConnectionState.SUBSCRIBED, LiveWsConnectionState.STALE, LiveWsConnectionState.DEGRADED}:
            self._send_ping()

    def _send_ping(self) -> None:
        try:
            self._send_policy_message({"type": "PING"})
        except Exception as exc:
            self._record_error(f"heartbeat ping failed: {exc}")
            self._degraded_reason = self._last_error
            self._set_state(LiveWsConnectionState.DEGRADED)
            self._schedule_reconnect(self._last_error)
            return
        self._heartbeat_sent_count += 1
        self._emit_diagnostics()

    def _check_staleness(self) -> None:
        elapsed_ms = self._elapsed_since_last_seen_ms()
        if elapsed_ms is None:
            return
        if self.config.pong_timeout_ms > 0 and elapsed_ms > self.config.pong_timeout_ms and self._state == LiveWsConnectionState.SUBSCRIBED:
            self._mark_stale(f"pong timeout after {elapsed_ms}ms")
        if self.config.stale_after_ms > 0 and elapsed_ms > self.config.stale_after_ms:
            self._mark_stale(f"no live event seen for {elapsed_ms}ms")

    def _mark_stale(self, reason: str) -> None:
        self._stale_count += 1
        self._degraded_reason = reason
        if self._state != LiveWsConnectionState.STALE:
            self._set_state(LiveWsConnectionState.STALE)
        else:
            self._emit_diagnostics()

    def _schedule_reconnect(self, reason: str) -> None:
        if self._closed or not self.config.enabled:
            return
        if self._reconnect_attempts >= self.config.reconnect_max_attempts:
            self._degraded_reason = f"reconnect attempts exhausted: {reason}"
            self._set_state(LiveWsConnectionState.DEGRADED)
            return
        self._reconnect_attempts += 1
        self._degraded_reason = reason
        self._set_state(LiveWsConnectionState.RECONNECTING)
        delay_ms = self._reconnect_delay_ms(self._reconnect_attempts)
        if self._reconnect_timer is None:
            self._reconnect_timer = self._timer_factory()
            self._set_timer_single_shot(self._reconnect_timer, True)
            self._connect_timer(self._reconnect_timer, self._perform_reconnect)
        self._start_timer(self._reconnect_timer, delay_ms)

    def _perform_reconnect(self) -> None:
        if self._closed or not self.config.enabled:
            return
        if self._reconnect_attempts > self.config.reconnect_max_attempts:
            self._degraded_reason = "reconnect attempts exhausted"
            self._set_state(LiveWsConnectionState.DEGRADED)
            return
        try:
            if self._socket is None:
                self._socket = self._socket_factory()
                self._wire_socket(self._socket)
            self._socket.open(QUrl(self.config.ws_url))
        except Exception as exc:
            self._record_error(f"websocket reconnect failed: {exc}")
            self._schedule_reconnect(self._last_error)

    def _reconnect_delay_ms(self, attempt: int) -> int:
        base = min(
            max(1, self.config.reconnect_max_ms),
            max(1, self.config.reconnect_initial_ms) * (2 ** max(0, attempt - 1)),
        )
        jitter = random.randint(0, max(0, self.config.reconnect_jitter_ms)) if self.config.reconnect_jitter_ms else 0
        return min(max(1, self.config.reconnect_max_ms), base + jitter)

    def _stop_reconnect_timer(self) -> None:
        if self._reconnect_timer is not None:
            self._stop_timer(self._reconnect_timer)

    def _mark_seen(self, value: str | None = None) -> None:
        self._last_seen_at = value or utc_now_iso()
        if self._state == LiveWsConnectionState.STALE:
            self._degraded_reason = ""
            self._set_state(LiveWsConnectionState.SUBSCRIBED if self._subscribed else LiveWsConnectionState.CONNECTED)

    def _elapsed_since_last_seen_ms(self) -> int | None:
        if not self._last_seen_at:
            return None
        try:
            seen_at = datetime.fromisoformat(self._last_seen_at.replace("Z", "+00:00"))
        except ValueError:
            return None
        now = datetime.now(timezone.utc)
        return max(0, int((now - seen_at).total_seconds() * 1000))

    def _connect_timer(self, timer: Any, callback: Callable[[], None]) -> None:
        timer.timeout.connect(callback)

    def _start_timer(self, timer: Any, interval_ms: int) -> None:
        timer.start(max(1, int(interval_ms)))

    def _stop_timer(self, timer: Any) -> None:
        timer.stop()

    def _set_timer_single_shot(self, timer: Any, single_shot: bool) -> None:
        if hasattr(timer, "setSingleShot"):
            timer.setSingleShot(single_shot)
