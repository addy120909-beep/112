from __future__ import annotations

from datetime import datetime
from typing import Any

from trading_system.mission_control.v4_events.types import (
    SOURCE_MISSING,
    V4CouncilOverlay,
    V4CounterfactualOverlay,
    V4EpisodeOverlay,
    V4EventRecord,
    V4LearningOverlay,
    V4MissionOverlay,
    V4NarrativeOverlay,
    V4SourceStatus,
    V4TimelineOverlay,
)


def map_events_to_overlay(events: list[V4EventRecord], status: V4SourceStatus) -> V4MissionOverlay:
    if not events:
        return V4MissionOverlay(
            source_status=status,
            council=_missing_council(status),
        )
    return V4MissionOverlay(
        source_status=status,
        events=events,
        narrative=_narrative(events, status),
        timeline=_timeline(events),
        episodes=_episodes(events),
        counterfactual=_counterfactual(events, status),
        council=_council(events, status),
        learning=_learning(events),
    )


def _narrative(events: list[V4EventRecord], status: V4SourceStatus) -> V4NarrativeOverlay | None:
    decision = _last(events, ["DECISION_EVENT"])
    mind = _last(events, ["MIND_STATE_UPDATE"])
    perception = _last(events, ["PERCEPTION_UPDATE"])
    arbiter = _last(events, ["ARBITER_DECISION"])
    intent = _last(events, ["EXECUTION_INTENT"])
    candidate = _last(events, ["EXECUTION_CANDIDATE"])

    if decision is not None:
        payload = decision.payload
        action = _text(payload.get("action"), "OBSERVE")
        confidence = _percent(payload.get("confidence"))
        reasoning = _text(payload.get("narrative") or payload.get("reasoning"), "V4 decision replay is available.")
        return V4NarrativeOverlay(
            quote=f"[{status.label}] {reasoning}",
            recap=_text(payload.get("reasoning"), "Decision reasoning captured from V4 replay."),
            current_goal="Read-only V4 decision observation",
            next_action="Display event evidence only; no execution command is available from PySide.",
            confidence=confidence,
            action=action,
        )

    if mind is not None:
        payload = mind.payload
        state = _text(payload.get("state") or payload.get("mind_state"), "OBSERVE")
        reasoning = _text(payload.get("reasoning") or payload.get("narrative"), "Mind state update captured from V4.")
        return V4NarrativeOverlay(
            quote=f"[{status.label}] Mind state: {state}. {reasoning}",
            recap=reasoning,
            current_goal="Observe current V4 mind state",
            next_action="Display mind-state evidence only; PySide does not mutate strategy.",
            confidence=_percent(payload.get("confidence")),
            action=state,
        )

    if perception is not None:
        payload = perception.payload
        summary = _text(payload.get("summary") or payload.get("narrative"), "Perception update captured from V4.")
        return V4NarrativeOverlay(
            quote=f"[{status.label}] Perception: {summary}",
            recap=summary,
            current_goal="Observe market perception evidence",
            next_action="Keep perception as display-only context.",
            confidence=_percent(payload.get("confidence")),
            action="OBSERVE",
        )

    if arbiter is not None:
        payload = arbiter.payload
        action = _text(payload.get("final_action"), "OBSERVE")
        symbol = _text(payload.get("symbol"), "--")
        return V4NarrativeOverlay(
            quote=(
                f"[{status.label}] ChiefArbiter replay: {action} {symbol}; "
                f"consensus={_number(payload.get('council_consensus'))}, "
                f"conflict={_number(payload.get('internal_conflict'))}. "
                "This is observation, not permission to trade."
            ),
            recap=_text(payload.get("arbiter_reasoning"), "Council arbiter decision replay."),
            current_goal="Observe council reasoning",
            next_action="Keep RiskSentinel and Safe Promotion Gate as audit-only facts.",
            confidence=_percent(payload.get("confidence")),
            action=action,
        )

    if intent is not None:
        payload = intent.payload
        action = _text(payload.get("action"), "OBSERVE")
        symbol = _text(payload.get("symbol"), "--")
        return V4NarrativeOverlay(
            quote=(
                f"[{status.label}] Stage 1 audit intent replay: {action} {symbol}; "
                "execution_allowed=false, approved_for_live=false."
            ),
            recap=_text(payload.get("status"), "Dry-run audit record."),
            current_goal="Audit council bridge without execution",
            next_action="Continue read-only replay; do not send commands.",
            confidence="0%",
            action="AUDIT_ONLY",
        )

    if candidate is not None:
        payload = candidate.payload
        return V4NarrativeOverlay(
            quote=(
                f"[{status.label}] Execution candidate observed as shadow-only: "
                f"{_text(payload.get('action'), 'OBSERVE')} {_text(payload.get('symbol'), '--')}."
            ),
            recap="Candidate is displayed as audit data only.",
            current_goal="Observe candidate gate status",
            next_action="Require RiskSentinel, Safe Promotion Gate, and human approval outside PySide.",
            confidence="0%",
            action="AUDIT_ONLY",
        )
    return None


def _counterfactual(events: list[V4EventRecord], status: V4SourceStatus) -> V4CounterfactualOverlay | None:
    event = _last(events, ["COUNTERFACTUAL_EVENT"])
    if event is None:
        return None
    payload = event.payload
    actual_action = _text(
        payload.get("baseDecisionAction")
        or payload.get("actualAction")
        or payload.get("actual_action")
        or payload.get("decisionAction"),
        "UNKNOWN",
    )
    if_trade = _outcome(payload.get("ifTrade"), "No trade counterfactual detail.")
    if_wait = _outcome(payload.get("ifWait"), "No wait counterfactual detail.")
    conclusion = _text(payload.get("conclusion"), "")
    if conclusion:
        if_wait = f"{if_wait} Conclusion: {conclusion}"
    return V4CounterfactualOverlay(
        if_trade=f"actual={actual_action}; {if_trade}",
        if_wait=if_wait,
        regret_score=_number(payload.get("regretScore")),
        source=f"{status.label} / COUNTERFACTUAL_EVENT / actual={actual_action}",
    )


def _council(events: list[V4EventRecord], status: V4SourceStatus) -> V4CouncilOverlay:
    proposals = _last_items([_proposal_line(event) for event in events if event.event_type == "AGENT_PROPOSAL"], 4)
    critiques = _last_items([_critique_line(event) for event in events if event.event_type == "AGENT_CRITIQUE"], 3)
    conflict = _last(events, ["COUNCIL_CONFLICT_UPDATE"])
    arbiter = _last(events, ["ARBITER_DECISION"])
    vote = _last(events, ["COUNCIL_VOTE"])
    veto = _last(events, ["RISK_VETO"])
    candidate = _last(events, ["EXECUTION_CANDIDATE"])
    intent = _last(events, ["EXECUTION_INTENT"])

    if arbiter is not None:
        payload = arbiter.payload
        vetoed = bool(payload.get("risk_vetoed"))
        execution_candidate = bool(payload.get("execution_candidate"))
        status_text = f"{status.label}: Arbiter {_text(payload.get('final_action'), 'OBSERVE')}"
        summary = (
            f"Final={_text(payload.get('final_action'), 'OBSERVE')} "
            f"symbol={_text(payload.get('symbol'), '--')} "
            f"confidence={_percent(payload.get('confidence'))} "
            f"consensus={_number(payload.get('council_consensus'))} "
            f"conflict={_number(payload.get('internal_conflict'))}. "
            f"Winning={_join(payload.get('winning_agents'))}; "
            f"Dissenting={_join(payload.get('dissenting_agents'))}. "
            f"Reason: {_text(payload.get('arbiter_reasoning'), '--')}"
        )
        if proposals:
            summary += f"\nProposals: {' | '.join(proposals)}"
        if critiques:
            summary += f"\nCritiques: {' | '.join(critiques)}"
        if vote is not None:
            summary += f"\nVote: {_vote_line(vote)}"
        if conflict is not None:
            summary += f"\nConflict: {_conflict_line(conflict)}"
        risk_note = "RiskSentinel vetoed this decision." if vetoed else "RiskSentinel did not veto this replayed decision."
        if veto is not None:
            risk_note += f" {_veto_line(veto)}"
        dry_run_note = (
            f"execution_candidate={str(execution_candidate).lower()}; PySide treats it as audit-only and emits no command. "
            "execution_allowed=false; approved_for_live=false."
        )
        if candidate is not None:
            dry_run_note += (
                f" Candidate gate={_text(candidate.payload.get('validation_status'), '--')}; "
                f"shadow_mode={_text(candidate.payload.get('shadow_mode'), True)}; "
                f"approved_for_live={_text(candidate.payload.get('approved_for_live'), False)}."
            )
        if intent is not None:
            dry_run_note += (
                f" Stage1 intent={_text(intent.payload.get('status'), '--')}; "
                f"dry_run={_text(intent.payload.get('dry_run'), True)}; "
                "execution_allowed=false; approved_for_live=false."
            )
        return V4CouncilOverlay(True, status_text, summary, risk_note, dry_run_note)

    if vote is not None or veto is not None:
        vote_payload = vote.payload if vote else {}
        veto_payload = veto.payload if veto else {}
        summary = (
            f"Consensus={_text(vote_payload.get('consensus_action'), '--')} "
            f"score={_number(vote_payload.get('consensus_score'))} "
            f"conflict={_number(vote_payload.get('conflict_score'))}."
        )
        if proposals:
            summary += f"\nProposals: {' | '.join(proposals)}"
        if conflict is not None:
            summary += f"\nConflict: {_conflict_line(conflict)}"
        risk_note = (
            f"Veto={_text(veto_payload.get('vetoed'), False)} "
            f"reason={_text(veto_payload.get('reason'), 'none')}."
        )
        dry_run_note = "Vote/veto data is observation-only; PySide has no execution channel."
        if candidate is not None:
            dry_run_note += (
                " Execution candidate audit-only; "
                f"shadow_mode={_text(candidate.payload.get('shadow_mode'), True)}; "
                "approved_for_live=false."
            )
        if intent is not None:
            dry_run_note += (
                " Execution intent audit-only; "
                f"dry_run={_text(intent.payload.get('dry_run'), True)}; "
                "execution_allowed=false; approved_for_live=false."
            )
        return V4CouncilOverlay(
            active=True,
            status=f"{status.label}: Council vote replay",
            summary=summary,
            risk_note=risk_note,
            dry_run_note=dry_run_note,
        )

    if intent is not None:
        payload = intent.payload
        controls = payload.get("risk_controls") if isinstance(payload.get("risk_controls"), dict) else {}
        summary = (
            f"Stage1 dry-run intent {payload.get('intent_id', '--')}: "
            f"{_text(payload.get('action'), 'OBSERVE')} {_text(payload.get('symbol'), '--')} "
            f"status={_text(payload.get('status'), '--')}."
        )
        risk_note = (
            f"OKX calls allowed={_text(controls.get('okx_call_allowed'), False)}; "
            f"Trade Engine calls allowed={_text(controls.get('trade_engine_call_allowed'), False)}."
        )
        return V4CouncilOverlay(
            active=True,
            status=f"{status.label}: Stage 1 audit replay",
            summary=summary,
            risk_note=risk_note,
            dry_run_note="Dry-run intent is audit evidence only; dry_run=true, execution_allowed=false and approved_for_live=false.",
        )

    return _missing_council(status)


def _learning(events: list[V4EventRecord]) -> V4LearningOverlay | None:
    items: list[str] = []
    behavior: list[str] = []
    suggestions: list[str] = []
    versions: list[str] = []

    for event in events[-120:]:
        payload = event.payload
        if event.event_type == "LEARNING_UPDATE":
            reward = payload.get("reward") if isinstance(payload.get("reward"), dict) else {}
            items.append(
                f"学习轨迹={_text(payload.get('trajectoryId'), '--')} "
                f"最终得分={_number(reward.get('finalScore'))} "
                f"影子模式={_text(payload.get('shadowMode'), True)} 仅观察"
            )
        elif event.event_type == "AGENT_LEARNING_UPDATE":
            behavior.append(
                f"{_text(payload.get('agent_id'), '--')}：奖励={_number(payload.get('reward_score'))}，"
                f"后悔={_number(payload.get('regret_score'))}，票权={_number(payload.get('updated_vote_weight'))}（仅观察）"
            )
        elif event.event_type == "STRATEGY_VERSION_EVENT":
            versions.append(
                f"策略版本={_text(payload.get('version'), '--')}：{_text(payload.get('reason'), 'version update')}；"
                f"实盘批准={_text(payload.get('approved_for_live') or payload.get('executionApproved'), False)}（只读记录）"
            )
        elif event.event_type == "PROMOTION_GATE_EVENT":
            suggestions.append(
                f"晋级门审计 {_text(payload.get('version'), '--')}："
                f"批准={_text(payload.get('approved'), False)}；理由={_text(payload.get('reason'), '--')}；仅观察"
            )

    if not any([items, behavior, suggestions, versions]):
        return None
    return V4LearningOverlay(
        patterns=_last_items(items, 4),
        behavior=_last_items(behavior, 4),
        suggestions=_last_items(suggestions, 4),
        versions=_last_items(versions, 4),
    )


def _timeline(events: list[V4EventRecord]) -> list[V4TimelineOverlay]:
    selected = _selected_events(events, 6)
    steps: list[V4TimelineOverlay] = []
    for index, event in enumerate(selected):
        steps.append(
            V4TimelineOverlay(
                time=_display_time(event),
                title=_event_title(event),
                detail=_event_detail(event),
                active=index == 0,
                tone=_event_tone(event),
            )
        )
    return steps


def _episodes(events: list[V4EventRecord]) -> list[V4EpisodeOverlay]:
    selected = _selected_events(events, 8)
    return [
        V4EpisodeOverlay(
            time=_display_time(event),
            title=_event_title(event),
            body=_short(_event_detail(event), 90),
            badge=event.event_type,
            active=index == 0,
            tone=_event_tone(event),
        )
        for index, event in enumerate(selected)
    ]


def _selected_events(events: list[V4EventRecord], limit: int) -> list[V4EventRecord]:
    interesting = {
        "DECISION_EVENT",
        "MIND_STATE_UPDATE",
        "PERCEPTION_UPDATE",
        "COUNTERFACTUAL_EVENT",
        "LEARNING_UPDATE",
        "STRATEGY_VERSION_EVENT",
        "PROMOTION_GATE_EVENT",
        "AGENT_PROPOSAL",
        "AGENT_CRITIQUE",
        "COUNCIL_VOTE",
        "COUNCIL_CONFLICT_UPDATE",
        "RISK_VETO",
        "ARBITER_DECISION",
        "EXECUTION_CANDIDATE",
        "EXECUTION_INTENT",
        "MEMORY_WRITE",
        "AGENT_MEMORY_WRITE",
        "AGENT_LEARNING_UPDATE",
        "AGENT_ERROR",
        "UNKNOWN_EVENT",
    }
    return [event for event in reversed(events) if event.event_type in interesting][:limit]


def _last(events: list[V4EventRecord], event_types: list[str]) -> V4EventRecord | None:
    wanted = set(event_types)
    for event in reversed(events):
        if event.event_type in wanted:
            return event
    return None


def _missing_council(status: V4SourceStatus) -> V4CouncilOverlay:
    if status.label == SOURCE_MISSING:
        return V4CouncilOverlay(
            active=False,
            status="V4 replay missing",
            summary=status.message,
            risk_note="PySide remains read-only and falls back to Python snapshot.",
            dry_run_note="No WebSocket, OKX, Trade Engine, command, or write-back path is active.",
        )
    return V4CouncilOverlay(
        active=False,
        status=f"{status.label}: no council event",
        summary=status.message,
        risk_note="No RiskSentinel replay event found in the current overlay.",
        dry_run_note="PySide remains observation-only.",
    )


def _event_title(event: V4EventRecord) -> str:
    mapping = {
        "DECISION_EVENT": "V4 decision",
        "MIND_STATE_UPDATE": "Mind state",
        "PERCEPTION_UPDATE": "Perception update",
        "COUNTERFACTUAL_EVENT": "Counterfactual",
        "LEARNING_UPDATE": "Learning update",
        "STRATEGY_VERSION_EVENT": "Strategy version",
        "PROMOTION_GATE_EVENT": "Promotion gate",
        "AGENT_PROPOSAL": "Agent proposal",
        "AGENT_CRITIQUE": "Agent critique",
        "COUNCIL_VOTE": "Council vote",
        "COUNCIL_CONFLICT_UPDATE": "Council conflict",
        "RISK_VETO": "Risk veto",
        "ARBITER_DECISION": "Arbiter decision",
        "EXECUTION_CANDIDATE": "Execution candidate audit",
        "EXECUTION_INTENT": "Stage 1 dry-run audit",
        "AGENT_LEARNING_UPDATE": "Agent learning",
        "AGENT_ERROR": "Agent error",
    }
    return mapping.get(event.event_type, event.event_type)


def _event_detail(event: V4EventRecord) -> str:
    payload = event.payload
    if event.event_type == "DECISION_EVENT":
        return f"{_text(payload.get('action'), 'OBSERVE')}: {_text(payload.get('reasoning'), '--')}"
    if event.event_type == "MIND_STATE_UPDATE":
        return (
            f"state={_text(payload.get('state') or payload.get('mind_state'), 'OBSERVE')} "
            f"confidence={_percent(payload.get('confidence'))} "
            f"reason={_text(payload.get('reasoning'), '--')}"
        )
    if event.event_type == "PERCEPTION_UPDATE":
        return _text(payload.get("summary") or payload.get("narrative"), _short(str(payload), 120))
    if event.event_type == "ARBITER_DECISION":
        return (
            f"final={_text(payload.get('final_action'), 'OBSERVE')} "
            f"confidence={_percent(payload.get('confidence'))} "
            f"consensus={_number(payload.get('council_consensus'))} "
            f"conflict={_number(payload.get('internal_conflict'))}"
        )
    if event.event_type == "COUNCIL_VOTE":
        return (
            f"consensus={_text(payload.get('consensus_action'), '--')} "
            f"score={_number(payload.get('consensus_score'))} "
            f"risk_veto={_text(payload.get('risk_veto'), False)}"
        )
    if event.event_type == "RISK_VETO":
        return f"vetoed={_text(payload.get('vetoed'), False)} reason={_text(payload.get('reason'), 'none')}"
    if event.event_type == "EXECUTION_CANDIDATE":
        return (
            f"{_text(payload.get('action'), 'OBSERVE')} {_text(payload.get('symbol'), '--')} "
            f"shadow_mode={_text(payload.get('shadow_mode'), True)} approved_for_live=false audit-only"
        )
    if event.event_type == "EXECUTION_INTENT":
        return (
            f"{_text(payload.get('action'), 'OBSERVE')} {_text(payload.get('symbol'), '--')} "
            f"status={_text(payload.get('status'), '--')} dry_run=true execution_allowed=false approved_for_live=false audit-only"
        )
    if event.event_type == "COUNTERFACTUAL_EVENT":
        return f"regret={_number(payload.get('regretScore'))}; {_text(payload.get('conclusion'), '--')}"
    if event.event_type == "LEARNING_UPDATE":
        reward = payload.get("reward") if isinstance(payload.get("reward"), dict) else {}
        return (
            f"学习更新：轨迹={_text(payload.get('trajectoryId'), '--')} "
            f"最终得分={_number(reward.get('finalScore'))} "
            f"影子模式={_text(payload.get('shadowMode'), True)}；只读显示"
        )
    if event.event_type == "PROMOTION_GATE_EVENT":
        return (
            f"晋级门审计：版本={_text(payload.get('version'), '--')} "
            f"批准={_text(payload.get('approved'), False)} "
            f"理由={_text(payload.get('reason'), '--')}；仅观察"
        )
    if event.event_type == "AGENT_PROPOSAL":
        proposal = payload.get("proposal") if isinstance(payload.get("proposal"), dict) else {}
        return (
            f"{_text(payload.get('agent_name'), payload.get('agent_id'))}: "
            f"{_text(proposal.get('action'), 'OBSERVE')} confidence={_percent(proposal.get('confidence'))}"
        )
    if event.event_type == "AGENT_LEARNING_UPDATE":
        return (
            f"{_text(payload.get('agent_id'), '--')} reward={_number(payload.get('reward_score'))} "
            f"regret={_number(payload.get('regret_score'))}"
        )
    if event.event_type == "AGENT_CRITIQUE":
        return (
            f"{_text(payload.get('critic_agent_id'), '--')} -> {_text(payload.get('target_agent_id'), '--')}: "
            f"agreement={_number(payload.get('agreement_score'))} objection={_number(payload.get('objection_level'))}"
        )
    if event.event_type == "COUNCIL_CONFLICT_UPDATE":
        return _conflict_line(event)
    if event.event_type in {"MEMORY_WRITE", "AGENT_MEMORY_WRITE"}:
        return _text(payload.get("summary"), _short(str(payload), 120))
    if event.event_type == "STRATEGY_VERSION_EVENT":
        return f"{_text(payload.get('version'), '--')}: {_text(payload.get('reason'), 'version update')}"
    if event.event_type == "UNKNOWN_EVENT":
        return _text(payload.get("message"), "Unknown event captured safely.")
    return _short(str(payload), 120)


def _event_tone(event: V4EventRecord) -> str:
    if event.event_type in {"RISK_VETO", "AGENT_ERROR"}:
        return "warning"
    if event.event_type in {"LEARNING_UPDATE", "AGENT_LEARNING_UPDATE", "MEMORY_WRITE", "AGENT_MEMORY_WRITE"}:
        return "positive"
    return "primary"


def _display_time(event: V4EventRecord) -> str:
    created = event.payload.get("created_at") or event.timestamp
    text = str(created or "")
    if not text:
        numeric = event.payload.get("timestamp") or event.payload.get("candidate_timestamp")
        text = str(numeric or "")
    if "T" in text:
        try:
            return datetime.fromisoformat(text.replace("Z", "+00:00")).strftime("%H:%M:%S")
        except ValueError:
            return text[-8:] or "--"
    return text[-8:] or "--"


def _outcome(value: Any, fallback: str) -> str:
    if isinstance(value, dict):
        outcome = _text(value.get("expectedOutcome"), fallback)
        risk_delta = value.get("riskDelta")
        if risk_delta is not None:
            return f"{outcome} risk_delta={_number(risk_delta)}"
        return outcome
    return fallback


def _percent(value: Any) -> str:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return "--"
    if number <= 1:
        number *= 100
    return f"{number:.0f}%"


def _number(value: Any) -> str:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return "--"
    return f"{number:.2f}"


def _text(value: Any, default: Any = "--") -> str:
    if value is None:
        value = default
    text = str(value)
    return text if text else str(default)


def _short(value: str, limit: int) -> str:
    text = str(value)
    return text if len(text) <= limit else f"{text[: max(0, limit - 3)]}..."


def _last_items(items: list[str], limit: int) -> list[str]:
    return list(reversed(items[-limit:]))


def _proposal_line(event: V4EventRecord) -> str:
    payload = event.payload
    proposal = payload.get("proposal") if isinstance(payload.get("proposal"), dict) else {}
    return (
        f"{_text(payload.get('agent_name'), payload.get('agent_id'))}:"
        f"{_text(proposal.get('action'), 'OBSERVE')} "
        f"conf={_percent(proposal.get('confidence'))} risk={_number(proposal.get('risk_score'))}"
    )


def _critique_line(event: V4EventRecord) -> str:
    payload = event.payload
    return (
        f"{_text(payload.get('critic_agent_id'), '--')}->{_text(payload.get('target_agent_id'), '--')} "
        f"obj={_number(payload.get('objection_level'))}"
    )


def _vote_line(event: V4EventRecord) -> str:
    payload = event.payload
    votes = payload.get("votes") if isinstance(payload.get("votes"), list) else []
    vote_lines = []
    for vote in votes[:5]:
        if isinstance(vote, dict):
            vote_lines.append(
                f"{_text(vote.get('agent_id'), '--')}={_text(vote.get('action'), '--')}@{_number(vote.get('weight'))}"
            )
    suffix = f" votes[{'; '.join(vote_lines)}]" if vote_lines else ""
    return (
        f"consensus={_text(payload.get('consensus_action'), '--')} "
        f"score={_number(payload.get('consensus_score'))} "
        f"conflict={_number(payload.get('conflict_score'))}"
        f"{suffix}"
    )


def _conflict_line(event: V4EventRecord) -> str:
    payload = event.payload
    return (
        f"score={_number(payload.get('conflict_score'))}; "
        f"disagreeing={_join(payload.get('disagreeing_agents'))}; "
        f"reasons={_join(payload.get('reasons'))}"
    )


def _veto_line(event: V4EventRecord) -> str:
    payload = event.payload
    return (
        f"vetoed={_text(payload.get('vetoed'), False)}; "
        f"fallback={_text(payload.get('safety_fallback_action'), 'WAIT')}; "
        f"reason={_text(payload.get('reason'), 'none')}; "
        f"flags={_join(payload.get('risk_flags'))}"
    )


def _join(value: Any) -> str:
    if isinstance(value, list):
        items = [str(item) for item in value if str(item)]
        return ", ".join(items) if items else "--"
    return _text(value, "--")
