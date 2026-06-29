from __future__ import annotations

from typing import Any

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
)


SOURCE_LABEL_TEXT = {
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


EVENT_LABEL_TEXT = {
    "AGENT_PROPOSAL": "策略人格观点",
    "AGENT_CRITIQUE": "内部质疑",
    "COUNCIL_VOTE": "委员会投票",
    "COUNCIL_CONFLICT_UPDATE": "内部冲突",
    "RISK_VETO": "风险哨兵否决",
    "ARBITER_DECISION": "首席仲裁决策",
    "COUNTERFACTUAL_EVENT": "反事实复盘",
    "DECISION_EVENT": "决策事件",
    "MIND_STATE_UPDATE": "认知状态",
    "PERCEPTION_UPDATE": "市场感知",
    "LEARNING_UPDATE": "学习更新",
    "AGENT_LEARNING_UPDATE": "人格学习更新",
    "STRATEGY_VERSION_EVENT": "策略版本记录",
    "PROMOTION_GATE_EVENT": "晋级门审计",
    "MEMORY_WRITE": "记忆写入",
    "AGENT_MEMORY_WRITE": "人格记忆写入",
    "EXECUTION_CANDIDATE": "执行候选审计",
    "EXECUTION_INTENT": "执行意图审计",
    "UNKNOWN_EVENT": "未知事件",
}


FORBIDDEN_UI_TEXT = [
    "已下单",
    "已执行交易",
    "点击执行",
    "批准交易",
    "上线策略",
    "自动实盘",
    "学习已生效到实盘",
    "确认下单",
    "一键执行",
    "开启实盘",
    "立即交易",
]


def format_source_label(source_label: str | None) -> str:
    label = _normalize_source_label(source_label)
    return SOURCE_LABEL_TEXT.get(label, label)


def source_tone(source_label: str | None) -> str:
    return SOURCE_TONES.get(_normalize_source_label(source_label), "primary")


def format_event_type_label(event_type: str | None) -> str:
    label = str(event_type or "").strip()
    return EVENT_LABEL_TEXT.get(label, label or "事件")


def format_audit_label(event: Any) -> str:
    event_type = str(getattr(event, "event_type", event) or "")
    if "EXECUTION_CANDIDATE" in event_type or "执行候选" in event_type:
        return "执行候选审计"
    if "EXECUTION_INTENT" in event_type or "执行意图" in event_type:
        return "执行意图审计"
    if "PROMOTION_GATE_EVENT" in event_type or "晋级门" in event_type:
        return "晋级门审计"
    return "影子模式 / 仅审计"


def summarize_text(value: object, fallback: str = "暂无实时数据", limit: int = 88) -> str:
    text = str(value or "").replace("\r", " ").replace("\n", " ").strip()
    if not text or text in {"--", "-- / --", "None"}:
        text = fallback
    text = _strip_internal_source_fragments(text)
    text = _localize_reason_fragments(text)
    return text if len(text) <= limit else f"{text[: max(0, limit - 1)]}…"


def readable_value(value: object, fallback: str = "暂无数据") -> str:
    text = str(value or "").strip()
    return fallback if not text or text in {"--", "-- / --", "None"} else text


def _normalize_source_label(source_label: str | None) -> str:
    text = str(source_label or SOURCE_MISSING).strip()
    if " · " in text:
        text = text.rsplit(" · ", 1)[-1]
    return text or SOURCE_MISSING


def _strip_internal_source_fragments(text: str) -> str:
    cleaned = text
    for label, display in SOURCE_LABEL_TEXT.items():
        cleaned = cleaned.replace(f" · {label}", "")
        cleaned = cleaned.replace(f" {label}", "")
        cleaned = cleaned.replace(label, display)
    cleaned = cleaned.replace("V4 live", "实时流")
    cleaned = cleaned.replace("V4 replay", "回放")
    return cleaned


def _localize_reason_fragments(text: str) -> str:
    replacements = {
        "liquidity_thin": "流动性不足",
        "risk_confidence_gap": "风险信心缺口",
        "shadow_mode": "影子模式",
        "approved_for_live=false": "未批准实盘",
        "approved_for_live=False": "未批准实盘",
        "dry_run": "干运行",
        "vetoed=True": "否决=True",
        "vetoed=true": "否决=True",
        "fallback=REDUCE_RISK": "回退建议=降低风险",
        "action is REDUCE_RISK": "建议降低风险",
    }
    localized = text
    for needle, replacement in replacements.items():
        localized = localized.replace(needle, replacement)
    localized = _replace_action_token(localized, "WAIT", "等待")
    localized = _replace_action_token(localized, "OBSERVE", "观察")
    return localized


def _replace_action_token(text: str, token: str, label: str) -> str:
    import re

    return re.sub(rf"\b{token}\b(?!（{label}）)", f"{token}（{label}）", text)
