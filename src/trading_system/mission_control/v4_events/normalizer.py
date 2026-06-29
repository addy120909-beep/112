from __future__ import annotations

from typing import Any

from trading_system.mission_control.v4_events.types import V4EventRecord


def normalize_events(raw_events: list[dict[str, Any]], source_label: str) -> list[V4EventRecord]:
    records: list[V4EventRecord] = []
    for item in raw_events:
        record = normalize_event(item, source_label)
        if record is not None:
            records.append(record)
    return dedupe_events(records)


def dedupe_events(records: list[V4EventRecord]) -> list[V4EventRecord]:
    seen: set[str] = set()
    deduped: list[V4EventRecord] = []
    for record in records:
        key = record.event_id or f"{record.timestamp}:{record.event_type}:{record.source}:{record.payload}"
        if key in seen:
            continue
        seen.add(key)
        deduped.append(record)
    return deduped


def normalize_event(raw: dict[str, Any], source_label: str) -> V4EventRecord | None:
    if not isinstance(raw, dict):
        return None

    if _is_event_envelope(raw):
        payload = raw.get("payload")
        event_type = str(raw.get("type") or "")
        if not event_type:
            event_type = "UNKNOWN_EVENT"
        if event_type not in _KNOWN_EVENT_TYPES:
            payload = {
                "message": f"Unknown V4 event type: {event_type}",
                "recoverable": True,
                "originalType": event_type,
                "originalPayload": payload if isinstance(payload, dict) else {},
            }
            event_type = "UNKNOWN_EVENT"
        return V4EventRecord(
            event_id=str(raw.get("id") or ""),
            timestamp=str(raw.get("timestamp") or ""),
            event_type=event_type,
            source=str(raw.get("source") or "unknown"),
            payload=payload if isinstance(payload, dict) else {},
            source_label=source_label,
        )

    event_type = _infer_local_event_type(raw)
    if event_type is None:
        return None
    return V4EventRecord(
        event_id=_local_event_id(raw, event_type),
        timestamp=str(raw.get("created_at") or raw.get("timestamp") or raw.get("verification_date") or ""),
        event_type=event_type,
        source=_local_event_source(event_type),
        payload=dict(raw),
        source_label=source_label,
    )


def _is_event_envelope(raw: dict[str, Any]) -> bool:
    return all(key in raw for key in ["id", "timestamp", "type", "source", "payload"])


def _infer_local_event_type(raw: dict[str, Any]) -> str | None:
    if "intent_id" in raw and raw.get("stage") == "stage_1_dry_run":
        return "EXECUTION_INTENT"
    if "candidate_id" in raw and raw.get("shadow_mode") is True:
        return "EXECUTION_CANDIDATE"
    if "decision_id" in raw and "final_action" in raw:
        return "ARBITER_DECISION"
    if "verification_date" in raw and "decision" in raw:
        return "SYSTEM_ERROR"
    return None


def _local_event_id(raw: dict[str, Any], event_type: str) -> str:
    for key in ["id", "intent_id", "candidate_id", "decision_id"]:
        value = raw.get(key)
        if value:
            return str(value)
    return f"local_{event_type.lower()}"


def _local_event_source(event_type: str) -> str:
    if event_type == "EXECUTION_INTENT":
        return "council_execution_bridge"
    if event_type == "EXECUTION_CANDIDATE":
        return "chief_arbiter"
    if event_type == "ARBITER_DECISION":
        return "chief_arbiter"
    return "system"


_KNOWN_EVENT_TYPES = {
    "MARKET_TICK",
    "PERCEPTION_UPDATE",
    "MIND_STATE_UPDATE",
    "DECISION_EVENT",
    "OUTCOME_EVENT",
    "MEMORY_WRITE",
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
    "AGENT_MEMORY_WRITE",
    "AGENT_LEARNING_UPDATE",
    "AGENT_ERROR",
    "SYSTEM_ERROR",
    "CLIENT_SUBSCRIBED",
    "UNKNOWN_EVENT",
}
