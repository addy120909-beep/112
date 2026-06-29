from __future__ import annotations

from typing import Any

from trading_system.mission_control.v4_events.live_ws_types import READ_ONLY_CHANNEL_ALLOWLIST


ALLOWED_OUTBOUND_MESSAGE_TYPES = frozenset({"SUBSCRIBE", "PING", "PONG", "CLOSE"})

FORBIDDEN_OUTBOUND_MESSAGE_TYPES = frozenset(
    {
        "EVENT_PUBLISH",
        "ORDER",
        "TRADE",
        "EXECUTE",
        "APPROVE",
        "PROMOTE",
        "MUTATE",
        "LEARNING_UPDATE",
        "STRATEGY_UPDATE",
        "EXECUTION_CANDIDATE",
        "EXECUTION_INTENT",
    }
)


class OutboundMessageRejected(ValueError):
    pass


def is_allowed_outbound_message(message: dict[str, Any]) -> bool:
    try:
        validate_outbound_message(message)
    except OutboundMessageRejected:
        return False
    return True


def validate_outbound_message(message: dict[str, Any]) -> None:
    if not isinstance(message, dict):
        raise OutboundMessageRejected("outbound message must be a JSON object")
    message_type = str(message.get("type") or "").upper()
    if not message_type:
        raise OutboundMessageRejected("outbound message type is required")
    if message_type in FORBIDDEN_OUTBOUND_MESSAGE_TYPES:
        raise OutboundMessageRejected(f"forbidden outbound message type: {message_type}")
    if message_type not in ALLOWED_OUTBOUND_MESSAGE_TYPES:
        raise OutboundMessageRejected(f"unsupported outbound message type: {message_type}")
    if message_type == "SUBSCRIBE":
        channels = message.get("channels")
        if not isinstance(channels, list) or not channels:
            raise OutboundMessageRejected("SUBSCRIBE requires non-empty channels list")
        invalid = [item for item in channels if str(item) not in READ_ONLY_CHANNEL_ALLOWLIST]
        if invalid:
            raise OutboundMessageRejected(f"forbidden subscription channels: {invalid}")


def build_subscribe_message(channels: list[str]) -> dict[str, Any]:
    cleaned = [str(item).strip() for item in channels if str(item).strip()]
    invalid = [item for item in cleaned if item not in READ_ONLY_CHANNEL_ALLOWLIST]
    if invalid:
        raise OutboundMessageRejected(f"forbidden subscription channels: {invalid}")
    message = {"type": "SUBSCRIBE", "channels": cleaned}
    validate_outbound_message(message)
    return message
