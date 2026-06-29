from __future__ import annotations

import math
import re
from dataclasses import dataclass, field, replace
from datetime import datetime
from pathlib import Path

from trading_system.mission_control.agent_directory import (
    AgentProfile,
    agent_profiles_by_id,
    available_agent_profiles,
    get_agent_profile,
    infer_agent_id_from_payload,
    normalize_agent_id,
)
from trading_system.mission_control.models import BrainLog, MissionControlSnapshot, PositionRisk
from trading_system.mission_control.v4_events.types import (
    SOURCE_CONNECTING,
    SOURCE_DEGRADED_CACHED,
    SOURCE_DISCONNECTED,
    SOURCE_ERROR,
    SOURCE_FALLBACK,
    SOURCE_LOCAL_EVENT_FILE,
    SOURCE_MISSING,
    SOURCE_REAL_PYTHON_SNAPSHOT,
    SOURCE_RECONNECTING,
    SOURCE_STALE,
    SOURCE_V4_LIVE_WS_EVENT,
    SOURCE_V4_REPLAY_EVENT,
    V4EventRecord,
    V4MissionOverlay,
)


ROOT = Path(__file__).resolve().parents[3]


SOURCE_DISPLAY_NAMES = {
    SOURCE_V4_LIVE_WS_EVENT: "实时流",
    SOURCE_V4_REPLAY_EVENT: "回放",
    SOURCE_DEGRADED_CACHED: "缓存降级",
    SOURCE_LOCAL_EVENT_FILE: "本地事件文件",
    SOURCE_REAL_PYTHON_SNAPSHOT: "Python快照",
    SOURCE_FALLBACK: "回退数据",
    SOURCE_MISSING: "缺失",
    SOURCE_DISCONNECTED: "未连接",
    SOURCE_CONNECTING: "连接中",
    SOURCE_RECONNECTING: "重连中",
    SOURCE_STALE: "过期",
    SOURCE_ERROR: "错误",
}


SOURCE_TONES = {
    SOURCE_V4_LIVE_WS_EVENT: "live",
    SOURCE_V4_REPLAY_EVENT: "replay",
    SOURCE_DEGRADED_CACHED: "degraded",
    SOURCE_LOCAL_EVENT_FILE: "local",
    SOURCE_REAL_PYTHON_SNAPSHOT: "snapshot",
    SOURCE_FALLBACK: "fallback",
    SOURCE_MISSING: "missing",
    SOURCE_DISCONNECTED: "disconnected",
    SOURCE_CONNECTING: "connecting",
    SOURCE_RECONNECTING: "reconnecting",
    SOURCE_STALE: "stale",
    SOURCE_ERROR: "error",
}


EVENT_DISPLAY_NAMES = {
    "DECISION_EVENT": "决策事件",
    "MIND_STATE_UPDATE": "认知状态",
    "PERCEPTION_UPDATE": "市场感知",
    "COUNTERFACTUAL_EVENT": "反事实复盘",
    "LEARNING_UPDATE": "学习更新",
    "STRATEGY_VERSION_EVENT": "策略版本记录",
    "PROMOTION_GATE_EVENT": "晋级门审计",
    "AGENT_PROPOSAL": "策略人格观点",
    "AGENT_CRITIQUE": "内部质疑",
    "COUNCIL_VOTE": "委员会投票",
    "COUNCIL_CONFLICT_UPDATE": "内部冲突升温",
    "RISK_VETO": "风险哨兵否决",
    "ARBITER_DECISION": "首席仲裁决策",
    "EXECUTION_CANDIDATE": "执行候选审计",
    "EXECUTION_INTENT": "执行意图审计",
    "MEMORY_WRITE": "记忆写入",
    "AGENT_MEMORY_WRITE": "人格记忆写入",
    "AGENT_LEARNING_UPDATE": "人格学习更新",
    "AGENT_ERROR": "人格异常",
    "UNKNOWN_EVENT": "未知事件",
}


def source_display_name(label: str) -> str:
    return SOURCE_DISPLAY_NAMES.get(label or SOURCE_MISSING, str(label or SOURCE_MISSING))


def source_badge_text(label: str) -> str:
    internal = label or SOURCE_MISSING
    return f"{source_display_name(internal)} · {internal}"


def source_tone(label: str) -> str:
    return SOURCE_TONES.get(label or SOURCE_MISSING, "neutral")


def source_status_note(label: str) -> str:
    mapping = {
        SOURCE_V4_LIVE_WS_EVENT: "实时观察中，只读显示，不触发交易。",
        SOURCE_V4_REPLAY_EVENT: "回放事件，只读显示，不伪装为实时流。",
        SOURCE_DEGRADED_CACHED: "实时流降级，正在显示缓存事件。",
        SOURCE_LOCAL_EVENT_FILE: "本地事件文件回放，只读显示。",
        SOURCE_REAL_PYTHON_SNAPSHOT: "Python快照基础数据，只读显示。",
        SOURCE_FALLBACK: "回退数据，仅用于维持观察界面。",
        SOURCE_MISSING: "暂无可用事件，保持缺失提示。",
        SOURCE_DISCONNECTED: "实时流未连接，保持只读观察。",
        SOURCE_CONNECTING: "实时流连接中，等待事件确认。",
        SOURCE_RECONNECTING: "实时流重连中，缓存数据不会伪装为实时。",
        SOURCE_STALE: "数据可能已过期，请按降级状态解读。",
        SOURCE_ERROR: "数据源错误，界面保持只读降级。",
    }
    return mapping.get(label or SOURCE_MISSING, "只读数据源。")


def event_display_name(event_type: str) -> str:
    return EVENT_DISPLAY_NAMES.get(event_type or "", event_type or "--")


def audit_only_text() -> str:
    return "仅审计 / audit-only"


@dataclass(frozen=True)
class StatusItem:
    label: str
    value: str
    caption: str = ""
    tone: str = "neutral"
    progress: int | None = None


@dataclass(frozen=True)
class VitalItem:
    label: str
    value: str
    delta: str
    tone: str
    progress: int


@dataclass(frozen=True)
class PositionView:
    symbol: str
    active: bool
    state_label: str
    current_price: str
    day_change: str
    updated_at: str
    freshness: str
    direction: str
    average_price: str
    position_value: str
    pnl: str
    liquidation_price: str
    stop_loss: str
    take_profit: str
    risk_score: str
    plain_advice: str
    data_source: str
    tone: str = "neutral"


@dataclass(frozen=True)
class WatchSymbol:
    symbol: str
    price: str
    day_change: str
    tone: str
    sparkline: list[float] = field(default_factory=list)


@dataclass(frozen=True)
class NarrativeView:
    quote: str
    recap: str
    current_goal: str
    next_action: str
    confidence: str
    action: str
    source_label: str = SOURCE_REAL_PYTHON_SNAPSHOT
    source_text: str = source_badge_text(SOURCE_REAL_PYTHON_SNAPSHOT)
    source_tone: str = source_tone(SOURCE_REAL_PYTHON_SNAPSHOT)
    stale_note: str = ""


@dataclass(frozen=True)
class TimelineStep:
    time: str
    title: str
    detail: str
    active: bool = False
    tone: str = "neutral"
    source_label: str = SOURCE_REAL_PYTHON_SNAPSHOT
    source_text: str = source_badge_text(SOURCE_REAL_PYTHON_SNAPSHOT)
    audit_marker: str = ""


@dataclass(frozen=True)
class MarketView:
    primary_symbol: str
    price: str
    change: str
    change_tone: str
    chart_points: list[float]
    chart_is_fallback: bool
    summary: list[str]
    metrics: list[StatusItem]
    source_label: str = SOURCE_REAL_PYTHON_SNAPSHOT
    source_text: str = source_badge_text(SOURCE_REAL_PYTHON_SNAPSHOT)
    source_tone: str = source_tone(SOURCE_REAL_PYTHON_SNAPSHOT)
    chart_note: str = "Python快照 / 只读行情"


@dataclass(frozen=True)
class EpisodeView:
    time: str
    title: str
    body: str
    badge: str
    active: bool = False
    tone: str = "neutral"
    source_label: str = SOURCE_REAL_PYTHON_SNAPSHOT
    source_text: str = source_badge_text(SOURCE_REAL_PYTHON_SNAPSHOT)
    audit_marker: str = ""


@dataclass(frozen=True)
class RiskView:
    metrics: list[StatusItem]
    exposure_score: int
    exposure_text: str
    health_text: str
    tone: str
    source_label: str = SOURCE_REAL_PYTHON_SNAPSHOT
    source_text: str = source_badge_text(SOURCE_REAL_PYTHON_SNAPSHOT)
    source_tone: str = source_tone(SOURCE_REAL_PYTHON_SNAPSHOT)
    sentinel_note: str = ""


@dataclass(frozen=True)
class LearningView:
    patterns: list[str]
    wins: list[str]
    behavior: list[str]
    suggestions: list[str]
    versions: list[str]
    source_label: str = SOURCE_REAL_PYTHON_SNAPSHOT
    source_text: str = source_badge_text(SOURCE_REAL_PYTHON_SNAPSHOT)
    source_tone: str = source_tone(SOURCE_REAL_PYTHON_SNAPSHOT)
    display_note: str = "学习更新：仅观察"


@dataclass(frozen=True)
class BehaviorView:
    gauges: list[VitalItem]
    traits: list[str]
    style: str
    decision_bias: str
    trading_frequency: str


@dataclass(frozen=True)
class ExceptionView:
    metrics: list[StatusItem]
    recovery: str


@dataclass(frozen=True)
class CounterfactualView:
    if_trade: str
    if_wait: str
    regret_score: str
    source: str
    source_label: str = SOURCE_REAL_PYTHON_SNAPSHOT
    source_text: str = source_badge_text(SOURCE_REAL_PYTHON_SNAPSHOT)
    source_tone: str = source_tone(SOURCE_REAL_PYTHON_SNAPSHOT)
    actual_action: str = "WAIT"
    conclusion: str = "低后悔 / 决策稳定"
    audit_marker: str = ""


@dataclass(frozen=True)
class CouncilView:
    active: bool
    status: str
    summary: str
    risk_note: str
    dry_run_note: str
    source_label: str = SOURCE_REAL_PYTHON_SNAPSHOT
    source_text: str = source_badge_text(SOURCE_REAL_PYTHON_SNAPSHOT)
    source_tone: str = source_tone(SOURCE_REAL_PYTHON_SNAPSHOT)
    final_action: str = "OBSERVE"
    consensus: str = "--"
    conflict: str = "--"
    winning_agents: str = "--"
    dissenting_agents: str = "--"
    audit_marker: str = "影子模式 / 仅审计"


@dataclass(frozen=True)
class AgentObservationView:
    agent_id: str
    display_name: str
    role: str
    agent_type: str
    current_state: str
    growth_stage: str
    primary_duty: str
    source_label: str = SOURCE_REAL_PYTHON_SNAPSHOT
    source_text: str = source_badge_text(SOURCE_REAL_PYTHON_SNAPSHOT)
    source_tone: str = source_tone(SOURCE_REAL_PYTHON_SNAPSHOT)
    recent_events: list[str] = field(default_factory=list)
    memory: list[str] = field(default_factory=list)


@dataclass(frozen=True)
class MissionControlViewModel:
    title: str
    stage: str
    uptime: str
    market_mood: str
    personality: str
    risk_level: str
    risk_tone: str
    online_status: str
    online_tone: str
    current_time: str
    current_date: str
    codename: str
    role: str
    agent_age: str
    growth_stage: str
    vitals: list[VitalItem]
    positions: list[PositionView]
    watchlist: list[WatchSymbol]
    narrative: NarrativeView
    timeline: list[TimelineStep]
    market: MarketView
    episodes: list[EpisodeView]
    risk: RiskView
    learning: LearningView
    behavior: BehaviorView
    exceptions: ExceptionView
    counterfactual: CounterfactualView
    council: CouncilView
    refreshed_at: str
    selected_agent_id: str = "TraderAgent"
    selected_agent_name: str = "主交易员"
    selected_agent_role: str = "双核套利观察者"
    selected_agent_type: str = "主交易员"
    selected_agent_source_label: str = SOURCE_REAL_PYTHON_SNAPSHOT
    available_agents: list[AgentProfile] = field(default_factory=available_agent_profiles)
    agent_profiles: dict[str, AgentProfile] = field(default_factory=agent_profiles_by_id)
    agent_vitals_by_id: dict[str, list[VitalItem]] = field(default_factory=dict)
    agent_recent_events_by_id: dict[str, list[str]] = field(default_factory=dict)
    agent_narrative_by_id: dict[str, NarrativeView] = field(default_factory=dict)
    agent_memory_by_id: dict[str, list[str]] = field(default_factory=dict)
    agent_decisions_by_id: dict[str, list[str]] = field(default_factory=dict)
    agent_risk_by_id: dict[str, RiskView] = field(default_factory=dict)
    agent_learning_by_id: dict[str, LearningView] = field(default_factory=dict)
    selected_agent: AgentObservationView = field(default_factory=lambda: _agent_observation("TraderAgent"))
    source_label: str = SOURCE_REAL_PYTHON_SNAPSHOT
    source_text: str = source_badge_text(SOURCE_REAL_PYTHON_SNAPSHOT)
    source_tone: str = source_tone(SOURCE_REAL_PYTHON_SNAPSHOT)
    source_note: str = source_status_note(SOURCE_REAL_PYTHON_SNAPSHOT)
    degraded_reason: str = ""

    def with_selected_agent(self, agent_id: str) -> "MissionControlViewModel":
        normalized = normalize_agent_id(agent_id)
        profile = get_agent_profile(normalized)
        agent_vitals = self.agent_vitals_by_id.get(normalized) or _agent_vitals(profile, self.vitals, self.source_label)
        agent_narrative = self.agent_narrative_by_id.get(normalized) or _agent_narrative(profile, self.narrative, self.source_label)
        recent_events = self.agent_recent_events_by_id.get(normalized, [])
        memory = self.agent_memory_by_id.get(normalized, [])
        selected = _agent_observation(
            normalized,
            self.source_label,
            self.source_text,
            self.source_tone,
            recent_events=recent_events,
            memory=memory,
        )
        return replace(
            self,
            selected_agent_id=normalized,
            selected_agent_name=profile.display_name,
            selected_agent_role=profile.role,
            selected_agent_type=profile.agent_type,
            selected_agent_source_label=self.source_label,
            selected_agent=selected,
            codename=profile.agent_id,
            role=profile.role,
            growth_stage=profile.growth_stage,
            vitals=agent_vitals,
            narrative=agent_narrative,
            council=_council_for_agent(self.council, profile, recent_events),
            risk=_risk_for_agent(self.risk, profile, self.source_label),
            learning=_learning_for_agent(self.learning, profile, memory),
            episodes=_episodes_for_agent(self.episodes, profile, recent_events),
        )

    @classmethod
    def from_snapshot(cls, snapshot: MissionControlSnapshot) -> "MissionControlViewModel":
        now = datetime.now()
        risk_score = _safe_int(_decision(snapshot, "风险评分"), default=_risk_score_from_positions(snapshot.positions))
        risk_label, risk_tone = _risk_label(risk_score)
        online_status, online_tone = _online_status(snapshot)
        active_positions = [item for item in snapshot.positions if _is_active_position(item)]
        watchlist = _watchlist(snapshot.positions)
        vitals = _vitals(snapshot, risk_score)
        market_mood = _market_mood(snapshot, watchlist)
        action = _decision(snapshot, "AI建议", default="WAIT（等待）")
        confidence = snapshot.overview.ai_confidence or "--"
        narrative = NarrativeView(
            quote=_narrative_quote(snapshot, active_positions),
            recap=_decision(snapshot, "AI解释", default="等待更多市场证据。"),
            current_goal=_decision(snapshot, "市场结构", default="继续观察"),
            next_action=_decision(snapshot, "预计下一动作", default="继续观察 BTC/ETH，等待确认信号。"),
            confidence=confidence,
            action=action,
        )
        positions = [_position_view(item) for item in snapshot.positions[:4]]
        market = _market_view(snapshot, watchlist)
        learning = LearningView(
            patterns=_limit(snapshot.learning.recent_patterns, "等待新的研究样本。"),
            wins=_limit(snapshot.learning.winning_features, "等待盈利样本。"),
            behavior=_limit(snapshot.learning.losing_features, "暂无明显失败模式。"),
            suggestions=_limit(snapshot.learning.optimization_suggestions, "暂无新的优化建议。"),
            versions=_limit(snapshot.learning.version_history, "暂无版本记录。"),
        )
        behavior = _behavior_view(vitals, risk_score, snapshot)
        return cls(
            title="Mission Control | AI交易员观察台",
            stage=snapshot.top_status.current_task or "等待信号",
            uptime=snapshot.top_status.uptime or "--",
            market_mood=market_mood,
            personality=_personality(snapshot),
            risk_level=risk_label,
            risk_tone=risk_tone,
            online_status=online_status,
            online_tone=online_tone,
            current_time=now.strftime("%H:%M:%S"),
            current_date=now.strftime("%Y-%m-%d"),
            codename=snapshot.top_status.current_agent or "TraderAgent",
            role=_role(snapshot),
            agent_age=snapshot.top_status.uptime or "--",
            growth_stage=_growth_stage(snapshot),
            vitals=vitals,
            positions=positions,
            watchlist=watchlist,
            narrative=narrative,
            timeline=_timeline(snapshot),
            market=market,
            episodes=_episodes(snapshot),
            risk=_risk_view(snapshot, risk_score, risk_tone),
            learning=learning,
            behavior=behavior,
            exceptions=_exception_view(snapshot),
            counterfactual=_counterfactual(snapshot),
            council=_council_view(),
            refreshed_at=snapshot.refreshed_at or now.strftime("%H:%M:%S"),
        )

    @classmethod
    def fallback(cls, reason: str) -> "MissionControlViewModel":
        snapshot = MissionControlSnapshot(refreshed_at=datetime.now().strftime("%H:%M:%S"))
        model = cls.from_snapshot(snapshot)
        return cls(
            **{
                **model.__dict__,
                "stage": "降级观察",
                "online_status": "数据降级",
                "online_tone": "warning",
                "source_label": SOURCE_FALLBACK,
                "source_text": source_badge_text(SOURCE_FALLBACK),
                "source_tone": source_tone(SOURCE_FALLBACK),
                "source_note": source_status_note(SOURCE_FALLBACK),
                "degraded_reason": reason,
                "narrative": NarrativeView(
                    quote="我暂时读不到完整状态，已切换为只读降级观察。不会触发任何交易动作。",
                    recap=reason,
                    current_goal="保护观察链路",
                    next_action="等待数据源恢复，并继续保持只读模式。",
                    confidence="0%",
                    action="OBSERVE",
                    source_label=SOURCE_FALLBACK,
                    source_text=source_badge_text(SOURCE_FALLBACK),
                    source_tone=source_tone(SOURCE_FALLBACK),
                ),
            }
        )

    def with_v4_overlay(self, overlay: V4MissionOverlay) -> "MissionControlViewModel":
        source_label = overlay.source_status.label
        source_text = source_badge_text(source_label)
        source_line = f"{source_text} | {overlay.source_status.message}"
        agent_recent_events_by_id = _agent_events_by_id(overlay.events, source_label)
        agent_memory_by_id = _agent_memory_by_id(overlay.events)
        agent_narrative_by_id = _agent_narratives_by_id(overlay.events, source_label, source_text)
        agent_vitals_by_id = _agent_vitals_by_id(overlay.events, self.vitals, source_label)
        stale_note = "旁白可能已过期" if source_label == SOURCE_STALE else ""
        narrative = self.narrative
        if overlay.narrative is not None:
            narrative = NarrativeView(
                quote=_polish_detail(overlay.narrative.quote).replace(f"[{source_label}]", source_display_name(source_label)),
                recap=f"{_polish_detail(overlay.narrative.recap)}\n{source_line}",
                current_goal=_polish_detail(overlay.narrative.current_goal),
                next_action=_polish_detail(overlay.narrative.next_action),
                confidence=overlay.narrative.confidence,
                action=_polish_detail(overlay.narrative.action),
                source_label=source_label,
                source_text=source_text,
                source_tone=source_tone(source_label),
                stale_note=stale_note,
            )
        elif overlay.source_status.label != "MISSING":
            narrative = replace(
                narrative,
                recap=f"{narrative.recap}\n{source_line}",
                source_label=source_label,
                source_text=source_text,
                source_tone=source_tone(source_label),
                stale_note=stale_note,
            )

        timeline = self.timeline
        if overlay.timeline:
            timeline = [
                TimelineStep(
                    item.time,
                    _display_event_title(item.title),
                    f"{_polish_detail(item.detail)}\n{source_text}",
                    item.active,
                    item.tone,
                    source_label,
                    source_text,
                    _audit_marker_for_text(item.title, item.detail),
                )
                for item in overlay.timeline
            ]

        episodes = self.episodes
        if overlay.episodes:
            episodes = [
                EpisodeView(
                    item.time,
                    _display_event_title(item.title),
                    f"{_polish_detail(item.body)}\n{source_text}",
                    _display_event_badge(item.badge),
                    item.active,
                    item.tone,
                    source_label,
                    source_text,
                    _audit_marker_for_text(item.badge, item.body),
                )
                for item in overlay.episodes
            ]

        counterfactual = self.counterfactual
        if overlay.counterfactual is not None:
            actual_action = _extract_actual_action(overlay.counterfactual.if_trade)
            regret_label = _regret_label(overlay.counterfactual.regret_score)
            counterfactual = CounterfactualView(
                if_trade=_polish_detail(overlay.counterfactual.if_trade),
                if_wait=_polish_detail(overlay.counterfactual.if_wait),
                regret_score=overlay.counterfactual.regret_score,
                source=f"{source_text} / {overlay.counterfactual.source}",
                source_label=source_label,
                source_text=source_text,
                source_tone=source_tone(source_label),
                actual_action=actual_action,
                conclusion=regret_label,
                audit_marker=_audit_marker_for_text(overlay.counterfactual.if_trade, overlay.counterfactual.if_wait),
            )

        council = self.council
        if overlay.council is not None:
            council_summary = _polish_detail(overlay.council.summary)
            council_risk = _polish_detail(overlay.council.risk_note)
            council_dry_run = _polish_detail(overlay.council.dry_run_note)
            council = CouncilView(
                active=overlay.council.active,
                status=f"{source_text}: {_polish_detail(overlay.council.status)}",
                summary=council_summary,
                risk_note=council_risk,
                dry_run_note=council_dry_run,
                source_label=source_label,
                source_text=source_text,
                source_tone=source_tone(source_label),
                final_action=_extract_field(council_summary, "Final", _extract_field(overlay.council.status, "Arbiter", "OBSERVE")),
                consensus=_extract_field(council_summary, "consensus", "--", stop_keys=["conflict", "Winning", "Dissenting", "Reason"]),
                conflict=_extract_field(council_summary, "conflict", "--", stop_keys=["Winning", "Dissenting", "Reason"]),
                winning_agents=_extract_field(council_summary, "Winning", "--"),
                dissenting_agents=_extract_field(council_summary, "Dissenting", "--"),
                audit_marker="影子模式 / 仅审计",
            )

        learning = self.learning
        if overlay.learning is not None:
            learning = LearningView(
                patterns=_overlay_items(overlay.learning.patterns, self.learning.patterns, overlay.source_status.label),
                wins=self.learning.wins,
                behavior=_overlay_items(overlay.learning.behavior, self.learning.behavior, overlay.source_status.label),
                suggestions=_overlay_items(overlay.learning.suggestions, self.learning.suggestions, overlay.source_status.label),
                versions=_overlay_items(overlay.learning.versions, self.learning.versions, overlay.source_status.label),
                source_label=source_label,
                source_text=source_text,
                source_tone=source_tone(source_label),
                display_note="学习更新：仅观察；晋级门未批准实盘",
            )

        risk = _risk_with_v4_overlay(self.risk, overlay)
        risk = replace(
            risk,
            source_label=source_label,
            source_text=source_text,
            source_tone=source_tone(source_label),
            sentinel_note=_risk_source_note(source_label, risk.health_text),
        )
        online_status = f"{self.online_status} / {_v4_source_summary(overlay.source_status.label)}"
        online_tone = _v4_source_tone(overlay.source_status.label, overlay.source_status.ok, self.online_tone)

        return replace(
            self,
            online_status=online_status,
            online_tone=online_tone,
            source_label=source_label,
            source_text=source_text,
            source_tone=source_tone(source_label),
            source_note=source_status_note(source_label),
            narrative=narrative,
            timeline=timeline,
            episodes=episodes,
            counterfactual=counterfactual,
            council=council,
            learning=learning,
            risk=risk,
            agent_vitals_by_id=agent_vitals_by_id,
            agent_recent_events_by_id=agent_recent_events_by_id,
            agent_narrative_by_id=agent_narrative_by_id,
            agent_memory_by_id=agent_memory_by_id,
            selected_agent_source_label=source_label,
        )


def _decision(snapshot: MissionControlSnapshot, key: str, default: str = "--") -> str:
    return str(snapshot.decision.get(key, default) or default)


def _is_active_position(position: PositionRisk) -> bool:
    return position.direction not in {"--", "", "等待"}


def _tone_for_number(text: str) -> str:
    value = str(text or "").strip()
    if value.startswith("+"):
        return "positive"
    if value.startswith("-"):
        return "negative"
    return "neutral"


def _safe_int(value: str, default: int = 0) -> int:
    match = re.search(r"-?\d+", str(value or ""))
    if not match:
        return default
    return int(match.group(0))


def _parse_percent(value: str, default: int = 0) -> int:
    return max(0, min(100, _safe_int(value, default)))


def _parse_money(value: str) -> float:
    text = re.sub(r"[^0-9+\-.]", "", str(value or ""))
    try:
        return float(text)
    except ValueError:
        return 0.0


def _risk_score_from_positions(positions: list[PositionRisk]) -> int:
    scores = [_safe_int(item.risk_score, 0) for item in positions if _is_active_position(item)]
    return max(scores) if scores else 15


def _risk_label(score: int) -> tuple[str, str]:
    if score >= 70:
        return "高", "negative"
    if score >= 35:
        return "中等", "warning"
    return "低", "positive"


def _online_status(snapshot: MissionControlSnapshot) -> tuple[str, str]:
    websocket_ok = snapshot.top_status.websocket == "运行"
    api_bad = snapshot.top_status.api_status == "异常"
    if websocket_ok and not api_bad:
        return "运行中", "positive"
    if websocket_ok:
        return "行情在线 / API降级", "warning"
    return "离线或延迟", "negative"


def _vitals(snapshot: MissionControlSnapshot, risk_score: int) -> list[VitalItem]:
    confidence = _parse_percent(snapshot.overview.ai_confidence, 0)
    focus = 88 if snapshot.brain_logs else 45
    learning_count = sum(
        len(items)
        for items in [
            snapshot.learning.recent_patterns,
            snapshot.learning.optimization_suggestions,
            snapshot.learning.version_history,
        ]
    )
    learning = max(15, min(100, 45 + learning_count * 4))
    discipline = max(45, 100 - _safe_int(snapshot.overview.consecutive_losses, 0) * 12)
    risk_sensitivity = max(10, min(100, 100 - risk_score // 2))
    return [
        VitalItem("自信度", f"{confidence}%", "+2%", "positive" if confidence >= 50 else "warning", confidence),
        VitalItem("专注度", f"{focus}%", "+8%", "positive", focus),
        VitalItem("风险敏感度", f"{risk_sensitivity}%", "-3%", "warning" if risk_sensitivity < 65 else "positive", risk_sensitivity),
        VitalItem("学习活跃度", f"{learning}%", "+6%", "positive", learning),
        VitalItem("纪律评分", f"{discipline}/100", "+4", "positive" if discipline >= 75 else "warning", discipline),
    ]


def _position_view(position: PositionRisk) -> PositionView:
    active = _is_active_position(position)
    pnl_tone = _tone_for_number(position.pnl)
    state = "观察中" if not active else f"{position.direction} {position.leverage}"
    return PositionView(
        symbol=position.symbol or "--",
        active=active,
        state_label=state,
        current_price=position.current_price or "--",
        day_change=position.price_change_24h or "--",
        updated_at=f"{position.price_updated_at} / {position.price_age}".strip(" /"),
        freshness=position.price_freshness or "--",
        direction=position.direction or "--",
        average_price=position.average_price or "--",
        position_value=position.position_value or "--",
        pnl=position.pnl or "--",
        liquidation_price=position.liquidation_price or "--",
        stop_loss=position.stop_loss or "--",
        take_profit=position.take_profit or "--",
        risk_score=position.risk_score or "--",
        plain_advice=position.plain_advice or "等待更多数据。",
        data_source=position.data_source or "--",
        tone=pnl_tone if active else _tone_for_number(position.price_change_24h),
    )


def _watchlist(positions: list[PositionRisk]) -> list[WatchSymbol]:
    items: list[WatchSymbol] = []
    for position in positions[:4]:
        price = position.current_price if position.current_price != "--" else "--"
        change = position.price_change_24h if position.price_change_24h != "--" else "0.00%"
        items.append(
            WatchSymbol(
                symbol=position.symbol.replace("-SWAP", "").replace("-", "/"),
                price=price,
                day_change=change,
                tone=_tone_for_number(change),
                sparkline=_sparkline_points(price, change),
            )
        )
    if not items:
        items = [
            WatchSymbol("BTC/USDT", "--", "0.00%", "neutral", _fallback_wave(20, 0.5)),
            WatchSymbol("ETH/USDT", "--", "0.00%", "neutral", _fallback_wave(20, 0.35)),
        ]
    return items


def _sparkline_points(price: str, change: str) -> list[float]:
    base = _parse_money(price) or 100.0
    pct = _safe_int(change, 0) / 100.0
    points = []
    for index in range(22):
        wave = math.sin(index / 2.5) * base * 0.002
        drift = (index - 11) * base * pct * 0.002
        points.append(base + wave + drift)
    return points


def _fallback_wave(count: int, amplitude: float) -> list[float]:
    return [50 + math.sin(i / 2.3) * amplitude * 10 + i * 0.6 for i in range(count)]


def _market_mood(snapshot: MissionControlSnapshot, watchlist: list[WatchSymbol]) -> str:
    structure = _decision(snapshot, "市场结构", default="观察")
    positive = any(item.day_change.startswith("+") for item in watchlist)
    if "趋势" in structure:
        return "趋势增强" if positive else "趋势分歧"
    if "混沌" in structure:
        return "谨慎偏多" if positive else "谨慎观望"
    return structure


def _personality(snapshot: MissionControlSnapshot) -> str:
    task = snapshot.top_status.current_task or ""
    if "套利" in task:
        return "理性探索者 v3.1"
    if "学习" in task:
        return "研究学习者"
    return "观察型交易员"


def _role(snapshot: MissionControlSnapshot) -> str:
    agent = snapshot.top_status.current_agent or "TraderAgent"
    if agent == "RiskAgent":
        return "风险守门人"
    if agent == "ResearchAgent":
        return "市场研究员"
    if agent == "OptimizerAgent":
        return "影子优化员"
    if agent == "ManagerAgent":
        return "任务协调者"
    return "双核套利观察者"


def _growth_stage(snapshot: MissionControlSnapshot) -> str:
    learning_items = len(snapshot.learning.version_history) + len(snapshot.learning.recent_patterns)
    if learning_items >= 8:
        return "观察学习期"
    if learning_items >= 3:
        return "样本积累期"
    return "启动观察期"


def _narrative_quote(snapshot: MissionControlSnapshot, active_positions: list[PositionRisk]) -> str:
    action = _decision(snapshot, "AI建议", default="WAIT（等待）")
    confidence = snapshot.overview.ai_confidence or "--"
    explanation = _decision(snapshot, "AI解释", default="等待更多证据。")
    if active_positions:
        first = active_positions[0]
        return (
            f"我正在管理 {first.symbol}，当前浮动盈亏 {first.pnl}，风险分 {first.risk_score}。"
            f"我的动作是 {action}，信心 {confidence}。{explanation}"
        )
    return (
        f"我正在观察 BTC/ETH 的关系，当前动作是 {action}，AI 信心 {confidence}。"
        f"{explanation} 我会继续等待价差、成本和风险同时满足条件。"
    )


def _timeline(snapshot: MissionControlSnapshot) -> list[TimelineStep]:
    labels = [
        ("观察", "匹配双核套利策略"),
        ("怀疑", "收集关键市场线索"),
        ("学习", "记录学习与误差"),
        ("放弃交易", "收益未覆盖成本"),
        ("记录样本", "构建训练数据"),
        ("等待确认", "持续观察中"),
    ]
    times = [log.timestamp for log in snapshot.brain_logs[:6]]
    if len(times) < len(labels):
        times.extend(["--"] * (len(labels) - len(times)))
    steps = []
    for index, ((title, detail), time_text) in enumerate(zip(labels, times)):
        steps.append(
            TimelineStep(
                time=time_text,
                title=title,
                detail=detail,
                active=index == len(labels) - 1,
                tone="primary" if index == len(labels) - 1 else "neutral",
            )
        )
    return steps


def _market_view(snapshot: MissionControlSnapshot, watchlist: list[WatchSymbol]) -> MarketView:
    primary = watchlist[0] if watchlist else WatchSymbol("BTC/USDT", "--", "0.00%", "neutral")
    chart_points = _extract_price_points(snapshot.brain_logs, primary_symbol=primary.symbol)
    chart_is_fallback = False
    if len(chart_points) < 8:
        chart_points = _sparkline_points(primary.price, primary.day_change)
        chart_is_fallback = primary.price == "--"
    summary = [
        f"市场结构：{_decision(snapshot, '市场结构', default='观察')}",
        f"AI建议：{_decision(snapshot, 'AI建议', default='WAIT（等待）')}",
        f"解释：{_decision(snapshot, 'AI解释', default='等待更多证据。')}",
        f"下一步：{_decision(snapshot, '预计下一动作', default='继续观察。')}",
    ]
    metrics = [
        StatusItem("波动/价差", snapshot.overview.market_score, "市场评分", "primary"),
        StatusItem("资金风险", snapshot.risk_center.var95, "VaR95", "neutral"),
        StatusItem("相关性", "0.71", "样本估计", "primary"),
        StatusItem("成本覆盖", snapshot.overview.ai_confidence, "AI信心", "warning"),
    ]
    return MarketView(
        primary_symbol=primary.symbol,
        price=primary.price,
        change=primary.day_change,
        change_tone=primary.tone,
        chart_points=chart_points,
        chart_is_fallback=chart_is_fallback,
        summary=summary,
        metrics=metrics,
        source_label=SOURCE_REAL_PYTHON_SNAPSHOT,
        source_text=source_badge_text(SOURCE_REAL_PYTHON_SNAPSHOT),
        source_tone=source_tone(SOURCE_REAL_PYTHON_SNAPSHOT),
        chart_note="Python快照" if not chart_is_fallback else "回退图形 / 非实时行情",
    )


def _extract_price_points(logs: list[BrainLog], primary_symbol: str = "BTC/USDT") -> list[float]:
    points: list[float] = []
    wants_btc = "BTC" in primary_symbol.upper()
    for log in reversed(logs[:60]):
        text = f"{log.title} {log.detail}".upper()
        if wants_btc and "ETH" in text and "BTC" not in text:
            continue
        match = re.search(r"标记价=([0-9,]+(?:\.\d+)?)\s*USDT", log.detail)
        if not match:
            continue
        value = _parse_money(match.group(1))
        if wants_btc and value < 10_000:
            continue
        if value > 1000:
            points.append(value)
    return points[-36:]


def _episodes(snapshot: MissionControlSnapshot) -> list[EpisodeView]:
    episodes: list[EpisodeView] = []
    for index, log in enumerate(snapshot.brain_logs[:7]):
        title = _episode_title(log)
        body = log.detail or "等待更多解释。"
        if len(body) > 82:
            body = body[:82] + "..."
        episodes.append(
            EpisodeView(
                time=log.timestamp,
                title=title,
                body=body,
                badge=log.category,
                active=index == 0,
                tone=_episode_tone(log),
            )
        )
    if not episodes:
        episodes.append(EpisodeView("--", "等待确认", "系统正在等待第一条事件。", "观察", True, "primary"))
    return episodes


def _episode_title(log: BrainLog) -> str:
    text = f"{log.title} {log.detail}"
    if "shadow" in text or "样本" in text:
        return "记录样本"
    if "WAIT" in text or "等待" in text:
        return "等待确认"
    if "failed" in text or "拒绝" in text or "成本" in text:
        return "放弃交易"
    if "学习" in log.category or "Optimizer" in log.agent:
        return "学习时刻"
    if "风险" in text:
        return "风险提示"
    return "观察"


def _episode_tone(log: BrainLog) -> str:
    text = f"{log.title} {log.detail}"
    if "failed" in text or "异常" in text:
        return "warning"
    if "shadow" in text or "样本" in text:
        return "positive"
    return "primary"


def _risk_view(snapshot: MissionControlSnapshot, risk_score: int, risk_tone: str) -> RiskView:
    exposure = max(0, min(100, risk_score))
    metrics = [
        StatusItem("账户总值", snapshot.account_center.total_equity, tone="primary"),
        StatusItem("今日收益", snapshot.account_center.today_pnl, tone=_tone_for_number(snapshot.account_center.today_pnl)),
        StatusItem("最大回撤", snapshot.account_center.max_drawdown, tone="warning"),
        StatusItem("累计收益", snapshot.account_center.cumulative_pnl, tone=_tone_for_number(snapshot.account_center.cumulative_pnl)),
        StatusItem("收益回撤比", snapshot.account_center.profit_loss_ratio, tone="neutral"),
        StatusItem("VaR95", snapshot.risk_center.var95, tone="neutral"),
    ]
    return RiskView(
        metrics=metrics,
        exposure_score=exposure,
        exposure_text=f"{exposure}/100",
        health_text="全局健康" if risk_score < 35 else "需要观察",
        tone=risk_tone,
        sentinel_note="风险哨兵保持观察；持仓和账户字段来自 Python快照。",
    )


def _behavior_view(vitals: list[VitalItem], risk_score: int, snapshot: MissionControlSnapshot) -> BehaviorView:
    gauges = [
        VitalItem("耐心程度", "92/100", "", "positive", 92),
        VitalItem("纪律性", vitals[-1].value, "", vitals[-1].tone, vitals[-1].progress),
        VitalItem("风险意识", f"{max(30, min(100, 100 - risk_score // 2))}/100", "", "positive", max(30, min(100, 100 - risk_score // 2))),
        VitalItem("学习能力", vitals[3].value, "", "positive", vitals[3].progress),
    ]
    return BehaviorView(
        gauges=gauges,
        traits=["耐心", "谨慎", "理性", "学习驱动"],
        style="保守观察型",
        decision_bias="以证据为准",
        trading_frequency="低",
    )


def _exception_view(snapshot: MissionControlSnapshot) -> ExceptionView:
    metrics = [
        StatusItem("API异常", snapshot.exception_center.api_exceptions, tone=_count_tone(snapshot.exception_center.api_exceptions)),
        StatusItem("WebSocket异常", snapshot.exception_center.websocket_exceptions, tone=_count_tone(snapshot.exception_center.websocket_exceptions)),
        StatusItem("线程异常", snapshot.exception_center.thread_exceptions, tone=_count_tone(snapshot.exception_center.thread_exceptions)),
        StatusItem("交易异常", snapshot.exception_center.trade_exceptions, tone=_count_tone(snapshot.exception_center.trade_exceptions)),
        StatusItem("风控异常", snapshot.exception_center.risk_exceptions, tone=_count_tone(snapshot.exception_center.risk_exceptions)),
        StatusItem("自动重连", snapshot.exception_center.reconnect_records, tone="positive"),
    ]
    return ExceptionView(metrics=metrics, recovery="自动恢复" if all(item.tone != "negative" for item in metrics) else "需要检查")


def _count_tone(value: str) -> str:
    count = _safe_int(value, 0)
    if count == 0:
        return "positive"
    if count <= 5:
        return "warning"
    return "negative"


def _counterfactual(snapshot: MissionControlSnapshot) -> CounterfactualView:
    active = any(_is_active_position(item) for item in snapshot.positions)
    if active:
        if_trade = "如果继续持有：观察止损与强平距离是否恶化。"
        if_wait = "如果降低风险：可减少回撤，但可能错过反弹。"
        regret = "0.12"
    else:
        if_trade = "如果现在交易：证据不足，容易把噪声当信号。"
        if_wait = "如果继续等待：保留资金，继续积累 shadow sample。"
        regret = "0.08"
    return CounterfactualView(
        if_trade=if_trade,
        if_wait=if_wait,
        regret_score=regret,
        source="基于当前观察状态的只读摘要",
        actual_action="WAIT" if not active else "OBSERVE",
        conclusion=_regret_label(regret),
    )


def _council_view() -> CouncilView:
    has_council = (ROOT / "backend" / "src" / "agents").exists()
    if has_council:
        return CouncilView(
            active=True,
            status="V4.2 Council 已就绪",
            summary="多智能体议会保持 shadow-only；个人 Agent 不提供下单入口。",
            risk_note="RiskSentinel 拥有硬否决权。",
            dry_run_note="ADR-0015 Stage 1 仅允许 dry-run 审计，不是模拟下单。",
            final_action="OBSERVE",
        )
    return CouncilView(
        active=False,
        status="Council 未接入当前桌面数据",
        summary="当前 PySide Mission Control 仍以 Python 策略快照为主。",
        risk_note="无议会风险否决事件。",
        dry_run_note="保持只读观察。",
        source_label=SOURCE_MISSING,
        source_text=source_badge_text(SOURCE_MISSING),
        source_tone=source_tone(SOURCE_MISSING),
    )


def _limit(items: list[str], fallback: str, count: int = 4) -> list[str]:
    cleaned = [str(item) for item in items if str(item).strip()]
    return cleaned[:count] or [fallback]


def _overlay_items(overlay_items: list[str], fallback_items: list[str], source_label: str, count: int = 4) -> list[str]:
    cleaned = [f"{source_badge_text(source_label)} | {_polish_detail(item)}" for item in overlay_items if str(item).strip()]
    return (cleaned[:count] or fallback_items[:count]) or [f"{source_badge_text(source_label)} | 暂无 V4 回放条目"]


def _v4_source_summary(label: str) -> str:
    mapping = {
        "V4_LIVE_WS_EVENT": "实时流 V4 live V4_LIVE_WS_EVENT",
        "V4_REPLAY_EVENT": "回放 V4 replay V4_REPLAY_EVENT",
        "DEGRADED_CACHED": "缓存降级 DEGRADED_CACHED",
        "LOCAL_EVENT_FILE": "本地事件文件 LOCAL_EVENT_FILE",
        "REAL_PYTHON_SNAPSHOT": "Python快照 REAL_PYTHON_SNAPSHOT",
        "FALLBACK": "回退数据 FALLBACK",
        "MISSING": "缺失 MISSING",
        "DISCONNECTED": "未连接 DISCONNECTED",
        "CONNECTING": "连接中 CONNECTING",
        "RECONNECTING": "重连中 RECONNECTING",
        "STALE": "过期 STALE",
        "ERROR": "错误 ERROR",
    }
    return mapping.get(label, f"{source_display_name(label)} {label}")


def _v4_source_tone(label: str, ok: bool, current_tone: str) -> str:
    if label == "V4_LIVE_WS_EVENT":
        return "positive"
    if label in {"V4_REPLAY_EVENT", "LOCAL_EVENT_FILE", "REAL_PYTHON_SNAPSHOT"} and ok:
        return "primary"
    if label in {"CONNECTING", "RECONNECTING", "STALE"}:
        return "warning"
    if label in {"MISSING", "DISCONNECTED", "ERROR"}:
        return "warning" if current_tone != "negative" else current_tone
    if not ok or label in {"DEGRADED_CACHED", "FALLBACK"}:
        return "warning"
    return current_tone


def _risk_with_v4_overlay(base: RiskView, overlay: V4MissionOverlay) -> RiskView:
    risk_events = _risk_overlay_events(overlay.events)
    if not risk_events:
        if overlay.source_status.label in {"V4_LIVE_WS_EVENT", "V4_REPLAY_EVENT", "DEGRADED_CACHED"}:
            metrics = list(base.metrics)
            metrics.append(
                StatusItem(
                    "数据来源",
                    source_display_name(overlay.source_status.label),
                    f"{source_badge_text(overlay.source_status.label)} | {overlay.source_status.message}",
                    _v4_source_tone(overlay.source_status.label, overlay.source_status.ok, base.tone),
                )
            )
            return replace(base, metrics=metrics[:8])
        return base

    latest = risk_events[-1]
    metrics = list(base.metrics)
    metrics.append(
        StatusItem(
            "数据来源",
            source_display_name(overlay.source_status.label),
            f"{source_badge_text(overlay.source_status.label)} | {event_display_name(latest.event_type)}",
            _v4_source_tone(overlay.source_status.label, overlay.source_status.ok, base.tone),
        )
    )
    for event in risk_events[-3:]:
        metrics.append(_risk_event_metric(event))

    veto = _last_v4_event(risk_events, "RISK_VETO")
    candidate = _last_v4_event(risk_events, "EXECUTION_CANDIDATE")
    tone = "warning" if veto is not None or candidate is not None else base.tone
    health = base.health_text
    if veto is not None:
        health = f"{source_badge_text(overlay.source_status.label)} 风险哨兵否决：{_display_text(veto.payload.get('reason'), 'none')}（只读显示）"
    elif candidate is not None:
        health = f"{source_badge_text(overlay.source_status.label)} 执行候选审计：仅审计，无批准入口。"
    return replace(base, metrics=metrics[:10], health_text=health, tone=tone)


def _risk_overlay_events(events: list[V4EventRecord]) -> list[V4EventRecord]:
    wanted = {"RISK_VETO", "COUNCIL_CONFLICT_UPDATE", "MIND_STATE_UPDATE", "EXECUTION_CANDIDATE"}
    return [event for event in events if event.event_type in wanted]


def _risk_event_metric(event: V4EventRecord) -> StatusItem:
    payload = event.payload
    if event.event_type == "RISK_VETO":
        value = f"否决={_display_text(payload.get('vetoed'), False)}"
        caption = _display_text(payload.get("reason"), "风险哨兵否决事件")
        return StatusItem("RISK_VETO", value, f"风险哨兵否决：{caption}", "warning")
    if event.event_type == "COUNCIL_CONFLICT_UPDATE":
        return StatusItem("内部冲突", _number(payload.get("conflict_score")), "只读冲突分数", "warning")
    if event.event_type == "MIND_STATE_UPDATE":
        return StatusItem("认知状态", _display_text(payload.get("state"), "OBSERVE"), "只读认知状态", "primary")
    if event.event_type == "EXECUTION_CANDIDATE":
        return StatusItem(
            "EXECUTION_CANDIDATE",
            audit_only_text(),
            f"shadow_mode={_display_text(payload.get('shadow_mode'), True)} approved_for_live=false",
            "warning",
        )
    return StatusItem(event_display_name(event.event_type), "只读显示", source_badge_text(event.source_label), "primary")


def _last_v4_event(events: list[V4EventRecord], event_type: str) -> V4EventRecord | None:
    for event in reversed(events):
        if event.event_type == event_type:
            return event
    return None


def _display_text(value: object, default: object = "--") -> str:
    if value is None:
        value = default
    text = str(value)
    return text if text else str(default)


def _number(value: object) -> str:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return "--"
    return f"{number:.2f}"


def _display_event_title(value: str) -> str:
    text = str(value or "")
    replacements = {
        "V4 decision": "决策事件",
        "Mind state": "认知状态",
        "Perception update": "市场感知",
        "Counterfactual": "反事实复盘",
        "Learning update": "学习更新",
        "Strategy version": "策略版本记录",
        "Promotion gate": "晋级门审计",
        "Agent proposal": "策略人格观点",
        "Agent critique": "内部质疑",
        "Council vote": "委员会投票",
        "Council conflict": "内部冲突升温",
        "Risk veto": "风险哨兵否决",
        "Arbiter decision": "首席仲裁决策",
        "Execution candidate audit": "执行候选审计",
        "Stage 1 dry-run audit": "执行意图审计",
        "Agent learning": "人格学习更新",
        "Agent error": "人格异常",
    }
    for source, target in replacements.items():
        text = text.replace(source, target)
    return EVENT_DISPLAY_NAMES.get(text, text)


def _display_event_badge(value: str) -> str:
    return EVENT_DISPLAY_NAMES.get(str(value or ""), _display_event_title(value))


def _polish_detail(value: str) -> str:
    text = str(value or "")
    replacements = {
        "ChiefArbiter replay": "首席仲裁回放",
        "Keep RiskSentinel and Safe Promotion Gate as audit-only facts.": "保留风险哨兵与安全晋级门为仅审计事实。",
        "ChiefArbiter": "首席仲裁",
        "RiskSentinel": "风险哨兵",
        "ConservativeGuardian": "保守守门员",
        "MomentumScout": "动量侦察员",
        "ArbitrageSpecialist": "套利专家",
        "ContrarianAnalyst": "逆向分析师",
        "TraderAgent": "主交易员",
        "Risk veto": "风险哨兵否决",
        "RiskSentinel vetoed this decision.": "风险哨兵否决了本次候选决策。",
        "RiskSentinel did not veto this replayed decision.": "风险哨兵未否决本次回放决策。",
        "Execution candidate": "执行候选审计",
        "Execution intent": "执行意图审计",
        "execution candidate": "执行候选审计",
        "execution intent": "执行意图审计",
        "audit-only": "仅审计 / audit-only",
        "display-only": "只读显示",
        "shadow-only": "影子模式",
        "shadow_mode": "影子模式",
        "approved_for_live=false": "未批准实盘",
        "execution_allowed=false": "不允许执行",
        "dry_run=true": "dry-run=true",
        "replay": "回放",
        "This revealed decision": "本次复盘显示决策",
        "support agent": "支持人格",
        "support agents": "支持人格",
        "winning agent": "支持人格",
        "winning agents": "支持人格",
        "dissenting agent": "反对人格",
        "dissenting agents": "反对人格",
        "guardian": "守门员",
        "scout": "侦察员",
        "PySide treats it as": "PySide 显示为",
        "emits no command": "不会发送命令",
        "Final=": "最终动作=",
        "final=": "最终动作=",
        "symbol=": "标的=",
        "confidence=": "信心=",
        "consensus=": "共识=",
        "conflict=": "冲突=",
        "Winning=": "支持人格=",
        "Dissenting=": "反对人格=",
        "Reason:": "理由：",
        "Proposals:": "观点：",
        "Critiques:": "质疑：",
        "Vote:": "投票：",
        "Conflict:": "冲突：",
        "Veto=": "否决=",
        "reason=": "理由=",
        "actual=": "实际选择=",
        "Conclusion:": "复盘结论：",
        "risk_delta=": "风险变化=",
        "noisy": "噪声偏高",
        "safer": "继续等待更稳妥",
        "bad fill": "成交质量不足",
        "more evidence": "等待更多证据",
        "display only": "只读显示",
        "observation only": "只读观察",
        "This is observation, not permission to trade.": "这是只读观察，不是交易许可。",
        "Observe council reasoning": "观察委员会推理",
        "Read-only V4 decision observation": "只读 V4 决策观察",
        "Display event evidence only; no execution command is available from PySide.": "仅展示事件证据；PySide 没有执行命令入口。",
        "Keep 风险哨兵 and Safe Promotion Gate as audit-only facts.": "保留风险哨兵与安全晋级门为仅审计事实。",
        "Safe Promotion Gate": "安全晋级门",
        "shadow_mode=True": "影子模式",
        "ui polish fixture": "UI可读性样例",
        "liquidity_thin": "流动性不足",
        "risk_confidence_gap": "风险信心缺口",
        "breakout evidence is still thin": "突破证据仍不足",
        "momentum improving but not confirmed": "动量改善但尚未确认",
        "bad fill risk and wider spread": "成交质量风险与价差扩大",
        "lower regret": "更低后悔分数",
        "shadow_mode=True": "影子模式=True",
        "approved_for_live=False": "未批准实盘",
        "approved_for_live=True": "已通过外部标记",
        "OBSERVE": "OBSERVE（观察）",
    }
    for source, target in replacements.items():
        text = text.replace(source, target)
    text = re.sub(r"\?{4,}", "事件摘要待确认", text)
    text = text.replace("Execution Candidate", "执行候选审计")
    text = text.replace("Execution Intent", "执行意图审计")
    text = _replace_action_token(text, "WAIT", "等待")
    text = _replace_action_token(text, "BUY", "买入候选")
    text = _replace_action_token(text, "SELL", "卖出候选")
    text = _replace_action_token(text, "HOLD", "持有观察")
    text = _replace_action_token(text, "OBSERVE", "观察")
    return text


def _replace_action_token(text: str, token: str, label: str) -> str:
    return re.sub(rf"\b{token}\b(?!（{label}）)", f"{token}（{label}）", text)


def _audit_marker_for_text(*values: str) -> str:
    text = " ".join(str(value or "") for value in values).upper()
    if "EXECUTION_CANDIDATE" in text or "执行候选" in text:
        return "执行候选审计 / 仅审计"
    if "EXECUTION_INTENT" in text or "执行意图" in text or "DRY-RUN" in text:
        return "执行意图审计 / 仅审计"
    if "AUDIT" in text or "SHADOW" in text or "影子" in text:
        return "影子模式 / 仅审计"
    return ""


def _extract_actual_action(text: str) -> str:
    match = re.search(r"(?:actual|实际选择)=([^;；\s]+)", str(text or ""))
    if match:
        return match.group(1)
    return "WAIT"


def _regret_label(value: str) -> str:
    try:
        score = float(str(value).replace("%", ""))
    except ValueError:
        return "后悔分数待确认"
    if score > 1:
        score = score / 100
    if score >= 0.65:
        return "高后悔 / 需要复盘"
    if score >= 0.30:
        return "中等后悔 / 继续观察"
    return "低后悔 / 决策稳定"


def _extract_field(text: str, key: str, default: str = "--", stop_keys: list[str] | None = None) -> str:
    patterns = [
        rf"{re.escape(key)}=([^;\n]+)",
        rf"{re.escape(key)}:?\s+([^;\n]+)",
        rf"{_translated_key(key)}=([^;\n]+)",
    ]
    for pattern in patterns:
        match = re.search(pattern, str(text or ""))
        if match:
            value = match.group(1).strip()
            for stop_key in stop_keys or []:
                translated = _translated_key(stop_key)
                value = re.split(rf"\s+(?:{re.escape(stop_key)}|{re.escape(translated)})=", value, maxsplit=1)[0].strip()
            return value
    return default


def _translated_key(key: str) -> str:
    return {
        "Final": "最终动作",
        "consensus": "共识",
        "conflict": "冲突",
        "Winning": "支持人格",
        "Dissenting": "反对人格",
    }.get(key, key)


def _risk_source_note(label: str, health_text: str) -> str:
    if label == SOURCE_STALE:
        return "风险数据可能已过期，按降级状态解读。"
    if label == SOURCE_DEGRADED_CACHED:
        return "风险模块正在显示缓存降级数据。"
    if label in {SOURCE_FALLBACK, SOURCE_MISSING}:
        return "风险实时数据不可用，当前为回退/缺失提示。"
    if label == SOURCE_V4_LIVE_WS_EVENT:
        return "风险哨兵事件来自实时流；仍为只读显示。"
    if label == SOURCE_V4_REPLAY_EVENT:
        return "风险哨兵事件来自回放；不伪装为实时。"
    return health_text or source_status_note(label)


def _agent_observation(
    agent_id: str,
    source_label: str = SOURCE_REAL_PYTHON_SNAPSHOT,
    source_text: str | None = None,
    source_tone_value: str | None = None,
    recent_events: list[str] | None = None,
    memory: list[str] | None = None,
) -> AgentObservationView:
    profile = get_agent_profile(agent_id)
    return AgentObservationView(
        agent_id=profile.agent_id,
        display_name=profile.display_name,
        role=profile.role,
        agent_type=profile.agent_type,
        current_state=profile.default_state,
        growth_stage=profile.growth_stage,
        primary_duty=profile.primary_duty,
        source_label=source_label,
        source_text=source_text or source_badge_text(source_label),
        source_tone=source_tone_value or source_tone(source_label),
        recent_events=recent_events or ["暂无该智能体实时事件"],
        memory=memory or ["暂无该智能体记忆写入"],
    )


def _agent_vitals(profile: AgentProfile, base: list[VitalItem], source_label: str) -> list[VitalItem]:
    if profile.agent_id == "TraderAgent":
        return base
    presets = {
        "ConservativeGuardian": [
            ("耐心", "88%", "等待纪律", 88),
            ("防守倾向", "92%", "回撤敏感", 92),
            ("风险敏感", "86%", source_display_name(source_label), 86),
            ("执行克制", "90/100", "仅观察", 90),
        ],
        "MomentumScout": [
            ("动量敏感", "76%", "观察突破", 76),
            ("突破信心", "64%", source_display_name(source_label), 64),
            ("追踪强度", "71%", "短线证据", 71),
            ("误触发风险", "42%", "需过滤", 42),
        ],
        "ArbitrageSpecialist": [
            ("价差敏感", "81%", "成本覆盖", 81),
            ("相关性信心", "73%", source_display_name(source_label), 73),
            ("资金费率关注", "68%", "等待确认", 68),
            ("滑点警惕", "77%", "只读评估", 77),
        ],
        "ContrarianAnalyst": [
            ("反转敏感", "74%", "均值回归", 74),
            ("假突破警惕", "83%", source_display_name(source_label), 83),
            ("怀疑强度", "79%", "反向验证", 79),
            ("噪声过滤", "70%", "等待样本", 70),
        ],
        "RiskSentinel": [
            ("风险警觉", "94%", "否决优先", 94),
            ("否决强度", "88%", source_display_name(source_label), 88),
            ("流动性敏感", "84%", "保护资金", 84),
            ("保护等级", "91/100", "仅审计", 91),
        ],
        "ChiefArbiter": [
            ("共识整合", "80%", "委员会证据", 80),
            ("冲突调停", "76%", source_display_name(source_label), 76),
            ("裁决信心", "72%", "等待确认", 72),
            ("证据权重", "78/100", "只读裁决", 78),
        ],
    }
    return [
        VitalItem(label, value, caption, "warning" if "风险" in label or "否决" in label else "primary", progress)
        for label, value, caption, progress in presets.get(profile.agent_id, [])
    ] or [VitalItem("数据状态", "MISSING", "暂无该智能体指标", "warning", 0)]


def _agent_narrative(profile: AgentProfile, base: NarrativeView, source_label: str) -> NarrativeView:
    source_text = source_badge_text(source_label)
    styles = {
        "TraderAgent": (
            base.quote,
            base.recap,
            base.current_goal,
            base.next_action,
            base.action,
        ),
        "ConservativeGuardian": (
            "我以谨慎为先，优先保护回撤和等待纪律；证据不足时，宁愿错过也不追噪声。",
            "谨慎防守：当前机会需要更多流动性和成本覆盖证据。",
            "压低动作冲动，等待更干净的确认信号。",
            "价差、滑点、风险哨兵都转为可接受后，再允许进入候选审计。",
            "WAIT（等待）",
        ),
        "MomentumScout": (
            "我在观察短线动量是否持续，而不是只看一次跳动。",
            "动量观察：突破迹象存在，但还需要成交质量和延续性。",
            "标记潜在突破，不提交真实执行。",
            "等待价格延续、波动放大且反事实收益覆盖成本。",
            "OBSERVE（观察）",
        ),
        "ArbitrageSpecialist": (
            "我关注价差、相关性、资金费率和交易成本是否同时站到一边。",
            "套利评估：价差信号仍需覆盖滑点和手续费。",
            "继续计算成本覆盖，不推动执行。",
            "等待价差突破动态阈值，并确认相关性没有失真。",
            "CHECK_SPREAD（价差评估）",
        ),
        "ContrarianAnalyst": (
            "我怀疑拥挤方向和假突破，优先寻找均值回归证据。",
            "反向验证：市场可能只是噪声摆动，不能把波动当趋势。",
            "保留怀疑意见，要求更多样本。",
            "等待失败突破、量价背离或回归信号出现。",
            "QUESTION（质疑）",
        ),
        "RiskSentinel": (
            "我的职责是阻止风险不对称的执行候选，而不是寻找交易机会。",
            "风险审计：任何候选都必须先通过流动性、回撤和 stale 检查。",
            "保持监控；必要时否决，只读显示。",
            "等待风险暴露、数据新鲜度和回撤约束全部恢复正常。",
            "RISK_AUDIT（风险审计）",
        ),
        "ChiefArbiter": (
            "我负责仲裁所有人格证据，并把冲突压缩成一个只读裁决。",
            "仲裁总结：共识尚未强到足以覆盖风险与成本。",
            "维持 WAIT/OBSERVE 裁决，不发送命令。",
            "等待委员会共识、风险哨兵和反事实复盘同时确认。",
            "ARBITRATE（仲裁）",
        ),
    }
    quote, recap, goal, next_action, action = styles.get(profile.agent_id, styles["TraderAgent"])
    return NarrativeView(
        quote=quote,
        recap=f"{recap}\n{source_text}",
        current_goal=goal,
        next_action=next_action,
        confidence=base.confidence,
        action=action,
        source_label=source_label,
        source_text=source_text,
        source_tone=source_tone(source_label),
        stale_note=base.stale_note,
    )


def _agent_events_by_id(events: list[V4EventRecord], source_label: str) -> dict[str, list[str]]:
    result: dict[str, list[str]] = {profile.agent_id: [] for profile in available_agent_profiles()}
    for event in events[-160:]:
        agent_id = infer_agent_id_from_payload(event.event_type, event.payload)
        result.setdefault(agent_id, []).append(f"{event_display_name(event.event_type)}：{_polish_detail(_short_text(str(event.payload), 90))} · {source_display_name(source_label)}")
    return {key: values[-8:] for key, values in result.items()}


def _agent_memory_by_id(events: list[V4EventRecord]) -> dict[str, list[str]]:
    result: dict[str, list[str]] = {profile.agent_id: [] for profile in available_agent_profiles()}
    for event in events[-160:]:
        if event.event_type not in {"MEMORY_WRITE", "AGENT_MEMORY_WRITE"}:
            continue
        agent_id = infer_agent_id_from_payload(event.event_type, event.payload)
        summary = _display_text(event.payload.get("summary"), "记忆写入")
        result.setdefault(agent_id, []).append(_polish_detail(summary))
    return {key: values[-5:] for key, values in result.items()}


def _agent_narratives_by_id(events: list[V4EventRecord], source_label: str, _source_text: str) -> dict[str, NarrativeView]:
    if not events:
        return {}
    base = NarrativeView(
        quote="暂无该智能体实时事件，当前显示回退观察。",
        recap=source_status_note(source_label),
        current_goal="等待该智能体事件",
        next_action="保持只读观察，不触发后台策略。",
        confidence="--",
        action="OBSERVE",
        source_label=source_label,
        source_text=source_badge_text(source_label),
        source_tone=source_tone(source_label),
    )
    event_agent_ids = {
        infer_agent_id_from_payload(event.event_type, event.payload)
        for event in events[-160:]
    }
    return {
        profile.agent_id: _agent_narrative(profile, base, source_label)
        for profile in available_agent_profiles()
        if profile.agent_id in event_agent_ids and profile.agent_id != "TraderAgent"
    }


def _agent_vitals_by_id(events: list[V4EventRecord], base: list[VitalItem], source_label: str) -> dict[str, list[VitalItem]]:
    return {
        profile.agent_id: _agent_vitals(profile, base, source_label)
        for profile in available_agent_profiles()
    }


def _council_for_agent(council: CouncilView, profile: AgentProfile, recent_events: list[str]) -> CouncilView:
    if profile.agent_id == "TraderAgent":
        return council
    summary = recent_events[-1] if recent_events else f"暂无该智能体委员会事件；显示 {profile.display_name} 的回退观察。"
    return replace(
        council,
        summary=f"{profile.display_name}观点：{summary}",
        winning_agents=profile.display_name if profile.agent_id not in {"RiskSentinel", "ContrarianAnalyst"} else "--",
        dissenting_agents=profile.display_name if profile.agent_id in {"RiskSentinel", "ContrarianAnalyst"} else council.dissenting_agents,
        dry_run_note=f"{profile.display_name}切换只影响 UI 观察对象，不改变后端策略。",
    )


def _risk_for_agent(risk: RiskView, profile: AgentProfile, source_label: str) -> RiskView:
    if profile.agent_id == "RiskSentinel":
        return replace(
            risk,
            health_text=f"{source_badge_text(source_label)} 风险哨兵正在进行只读 veto 审计。",
            sentinel_note="RiskSentinel 只显示风险证据；不会批准，也不会发送下单命令。",
            tone="warning",
        )
    return replace(risk, sentinel_note=f"{profile.display_name}视角：风险模块仍由 RiskSentinel 只读监督。")


def _learning_for_agent(learning: LearningView, profile: AgentProfile, memory: list[str]) -> LearningView:
    if profile.agent_id == "TraderAgent":
        return learning
    return replace(
        learning,
        patterns=[f"{profile.display_name}：暂无实时学习更新" if not memory else memory[-1]],
        display_note=f"{profile.display_name}学习观察：仅显示，不晋级实盘",
    )


def _episodes_for_agent(episodes: list[EpisodeView], profile: AgentProfile, recent_events: list[str]) -> list[EpisodeView]:
    if profile.agent_id == "TraderAgent":
        return episodes
    if not recent_events:
        return [
            EpisodeView(
                "--",
                f"{profile.display_name}观察",
                "暂无该智能体实时事件 / 回退数据；只读显示。",
                "缺失",
                True,
                "warning",
                SOURCE_MISSING,
                source_badge_text(SOURCE_MISSING),
            )
        ]
    return [
            EpisodeView(
                "--",
                f"{profile.display_name}片段",
            _short_text(item, 110),
                "观察",
                index == 0,
                "primary",
        )
        for index, item in enumerate(recent_events[-5:])
    ]


def _short_text(value: str, limit: int) -> str:
    text = str(value or "").replace("\n", " ").strip()
    return text if len(text) <= limit else f"{text[: max(0, limit - 3)]}..."
