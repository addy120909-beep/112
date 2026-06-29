from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any


SOURCE_REAL_PYTHON_SNAPSHOT = "REAL_PYTHON_SNAPSHOT"
SOURCE_V4_REPLAY_EVENT = "V4_REPLAY_EVENT"
SOURCE_V4_LIVE_WS_EVENT = "V4_LIVE_WS_EVENT"
SOURCE_DEGRADED_CACHED = "DEGRADED_CACHED"
SOURCE_LOCAL_EVENT_FILE = "LOCAL_EVENT_FILE"
SOURCE_FALLBACK = "FALLBACK"
SOURCE_MISSING = "MISSING"
SOURCE_DISCONNECTED = "DISCONNECTED"
SOURCE_CONNECTING = "CONNECTING"
SOURCE_RECONNECTING = "RECONNECTING"
SOURCE_STALE = "STALE"
SOURCE_ERROR = "ERROR"


@dataclass(frozen=True)
class V4SourceStatus:
    label: str
    ok: bool
    message: str
    event_count: int = 0
    fetched_at: str = ""
    endpoint: str = ""
    file_path: str = ""


@dataclass(frozen=True)
class V4EventRecord:
    event_id: str
    timestamp: str
    event_type: str
    source: str
    payload: dict[str, Any]
    source_label: str


@dataclass(frozen=True)
class V4NarrativeOverlay:
    quote: str
    recap: str
    current_goal: str
    next_action: str
    confidence: str
    action: str


@dataclass(frozen=True)
class V4TimelineOverlay:
    time: str
    title: str
    detail: str
    active: bool = False
    tone: str = "neutral"


@dataclass(frozen=True)
class V4EpisodeOverlay:
    time: str
    title: str
    body: str
    badge: str
    active: bool = False
    tone: str = "neutral"


@dataclass(frozen=True)
class V4CounterfactualOverlay:
    if_trade: str
    if_wait: str
    regret_score: str
    source: str


@dataclass(frozen=True)
class V4CouncilOverlay:
    active: bool
    status: str
    summary: str
    risk_note: str
    dry_run_note: str


@dataclass(frozen=True)
class V4LearningOverlay:
    patterns: list[str] = field(default_factory=list)
    behavior: list[str] = field(default_factory=list)
    suggestions: list[str] = field(default_factory=list)
    versions: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class V4MissionOverlay:
    source_status: V4SourceStatus
    events: list[V4EventRecord] = field(default_factory=list)
    narrative: V4NarrativeOverlay | None = None
    timeline: list[V4TimelineOverlay] = field(default_factory=list)
    episodes: list[V4EpisodeOverlay] = field(default_factory=list)
    counterfactual: V4CounterfactualOverlay | None = None
    council: V4CouncilOverlay | None = None
    learning: V4LearningOverlay | None = None

    @property
    def has_events(self) -> bool:
        return bool(self.events)

    @classmethod
    def missing(cls, message: str) -> "V4MissionOverlay":
        return cls(
            source_status=V4SourceStatus(
                label=SOURCE_MISSING,
                ok=False,
                message=message,
            )
        )
