from __future__ import annotations

import os
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum
from urllib.parse import urlsplit, urlunsplit


DEFAULT_READ_ONLY_CHANNELS = [
    "agents",
    "council",
    "risk",
    "decision",
    "counterfactual",
    "learning",
    "memory",
]

READ_ONLY_CHANNEL_ALLOWLIST = frozenset(DEFAULT_READ_ONLY_CHANNELS)


class LiveWsConnectionState(str, Enum):
    DISABLED = "DISABLED"
    CONNECTING = "CONNECTING"
    CONNECTED = "CONNECTED"
    SUBSCRIBING = "SUBSCRIBING"
    SUBSCRIBED = "SUBSCRIBED"
    DISCONNECTED = "DISCONNECTED"
    RECONNECTING = "RECONNECTING"
    DEGRADED = "DEGRADED"
    STALE = "STALE"
    ERROR = "ERROR"
    CLOSED = "CLOSED"


class LiveWsSourceLabel(str, Enum):
    V4_LIVE_WS_EVENT = "V4_LIVE_WS_EVENT"
    V4_REPLAY_EVENT = "V4_REPLAY_EVENT"
    DEGRADED_CACHED = "DEGRADED_CACHED"
    LOCAL_EVENT_FILE = "LOCAL_EVENT_FILE"
    REAL_PYTHON_SNAPSHOT = "REAL_PYTHON_SNAPSHOT"
    FALLBACK = "FALLBACK"
    MISSING = "MISSING"
    DISCONNECTED = "DISCONNECTED"
    CONNECTING = "CONNECTING"
    RECONNECTING = "RECONNECTING"
    STALE = "STALE"
    ERROR = "ERROR"


@dataclass(frozen=True)
class LiveWsConfig:
    enabled: bool = False
    ws_url: str = "ws://127.0.0.1:8787/ws"
    replay_url: str = "http://127.0.0.1:8787/replay"
    channels: list[str] = field(default_factory=lambda: list(DEFAULT_READ_ONLY_CHANNELS))
    max_events: int = 1000
    flush_ms: int = 500
    connect_timeout_ms: int = 5000
    ping_interval_ms: int = 15000
    pong_timeout_ms: int = 10000
    stale_after_ms: int = 30000
    reconnect_initial_ms: int = 1000
    reconnect_max_ms: int = 30000
    reconnect_jitter_ms: int = 500
    reconnect_max_attempts: int = 10
    replay_resync_on_reconnect: bool = True
    replay_resync_max_events: int = 500

    @classmethod
    def from_env(cls) -> "LiveWsConfig":
        return cls(
            enabled=_bool_env("MISSION_CONTROL_ENABLE_V4_LIVE_WS", False),
            ws_url=_resolve_ws_url(),
            replay_url=_resolve_replay_url(),
            channels=_channels_env("MISSION_CONTROL_V4_LIVE_CHANNELS", DEFAULT_READ_ONLY_CHANNELS),
            max_events=_positive_int_env("MISSION_CONTROL_V4_LIVE_MAX_EVENTS", 1000),
            flush_ms=_positive_int_env("MISSION_CONTROL_V4_LIVE_FLUSH_MS", 500),
            connect_timeout_ms=_positive_int_env("MISSION_CONTROL_V4_LIVE_CONNECT_TIMEOUT_MS", 5000),
            ping_interval_ms=_positive_int_env_any(
                ["MISSION_CONTROL_V4_LIVE_PING_MS", "MISSION_CONTROL_V4_LIVE_PING_INTERVAL_MS"],
                15000,
            ),
            pong_timeout_ms=_positive_int_env("MISSION_CONTROL_V4_LIVE_PONG_TIMEOUT_MS", 10000),
            stale_after_ms=_positive_int_env("MISSION_CONTROL_V4_LIVE_STALE_AFTER_MS", 30000),
            reconnect_initial_ms=_positive_int_env("MISSION_CONTROL_V4_LIVE_RECONNECT_INITIAL_MS", 1000),
            reconnect_max_ms=_positive_int_env("MISSION_CONTROL_V4_LIVE_RECONNECT_MAX_MS", 30000),
            reconnect_jitter_ms=_non_negative_int_env("MISSION_CONTROL_V4_LIVE_RECONNECT_JITTER_MS", 500),
            reconnect_max_attempts=_positive_int_env("MISSION_CONTROL_V4_LIVE_RECONNECT_MAX_ATTEMPTS", 10),
            replay_resync_on_reconnect=_bool_env("MISSION_CONTROL_V4_LIVE_REPLAY_RESYNC_ON_RECONNECT", True),
            replay_resync_max_events=_positive_int_env("MISSION_CONTROL_V4_LIVE_REPLAY_RESYNC_MAX_EVENTS", 500),
        )


@dataclass(frozen=True)
class LiveWsDiagnostics:
    state: LiveWsConnectionState
    source_label: LiveWsSourceLabel
    enabled: bool
    ws_url: str
    channels: tuple[str, ...]
    connected: bool = False
    subscribed: bool = False
    reconnect_attempts: int = 0
    received_count: int = 0
    normalized_count: int = 0
    malformed_count: int = 0
    unknown_count: int = 0
    heartbeat_sent_count: int = 0
    pong_received_count: int = 0
    stale_count: int = 0
    reconnect_count: int = 0
    last_event_type: str = ""
    last_error: str = ""
    last_connected_at: str = ""
    last_disconnected_at: str = ""
    last_received_at: str = ""
    last_seen_at: str = ""
    degraded_reason: str = ""


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds").replace("+00:00", "Z")


def _bool_env(name: str, default: bool) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}


def _positive_int_env(name: str, default: int) -> int:
    try:
        value = int(str(os.getenv(name, str(default))).strip())
    except ValueError:
        return default
    return value if value > 0 else default


def _positive_int_env_any(names: list[str], default: int) -> int:
    for name in names:
        if os.getenv(name) is not None:
            return _positive_int_env(name, default)
    return default


def _non_negative_int_env(name: str, default: int) -> int:
    try:
        value = int(str(os.getenv(name, str(default))).strip())
    except ValueError:
        return default
    return value if value >= 0 else default


def _channels_env(name: str, default: list[str]) -> list[str]:
    value = os.getenv(name)
    if not value:
        return list(default)
    channels = [item.strip() for item in value.split(",") if item.strip()]
    allowed = [item for item in channels if item in READ_ONLY_CHANNEL_ALLOWLIST]
    return allowed or list(default)


def _resolve_ws_url() -> str:
    explicit = os.getenv("MISSION_CONTROL_V4_WS_URL")
    if explicit:
        return explicit.strip()
    gateway_url = os.getenv("V4_GATEWAY_URL")
    if gateway_url:
        return _gateway_ws_url(gateway_url)
    return "ws://127.0.0.1:8787/ws"


def _resolve_replay_url() -> str:
    explicit = os.getenv("MISSION_CONTROL_V4_REPLAY_URL")
    if explicit:
        return explicit.strip()
    gateway_url = os.getenv("V4_GATEWAY_URL")
    if gateway_url:
        return _gateway_replay_url(gateway_url)
    return "http://127.0.0.1:8787/replay"


def _gateway_ws_url(gateway_url: str) -> str:
    parts = urlsplit(gateway_url.strip())
    scheme = "wss" if parts.scheme == "https" else "ws"
    path = parts.path.rstrip("/")
    for suffix in ("/events", "/replay", "/health"):
        if path.endswith(suffix):
            path = path[: -len(suffix)]
            break
    ws_path = f"{path}/ws" if path else "/ws"
    return urlunsplit((scheme, parts.netloc, ws_path, "", ""))


def _gateway_replay_url(gateway_url: str) -> str:
    parts = urlsplit(gateway_url.strip())
    path = parts.path.rstrip("/")
    for suffix in ("/events", "/health", "/ws"):
        if path.endswith(suffix):
            path = path[: -len(suffix)]
            break
    replay_path = path if path.endswith("/replay") else f"{path}/replay" if path else "/replay"
    return urlunsplit((parts.scheme or "http", parts.netloc, replay_path, "", ""))
