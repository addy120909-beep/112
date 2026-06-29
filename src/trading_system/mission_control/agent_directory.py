from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class AgentProfile:
    agent_id: str
    display_name: str
    short_name: str
    role: str
    agent_type: str
    primary_duty: str
    default_state: str
    growth_stage: str


AGENT_PROFILES: tuple[AgentProfile, ...] = (
    AgentProfile(
        "TraderAgent",
        "主交易员",
        "主交易员",
        "双核套利观察者",
        "主交易员",
        "汇总市场、风险、学习和委员会证据，只读观察，不触发交易。",
        "OBSERVING",
        "观察学习期",
    ),
    AgentProfile(
        "ConservativeGuardian",
        "保守守门员",
        "守门员",
        "防守与等待纪律",
        "内部策略人格",
        "在证据不足时降低动作倾向，保护回撤与流动性边界。",
        "WAITING",
        "谨慎防守期",
    ),
    AgentProfile(
        "MomentumScout",
        "动量侦察员",
        "动量",
        "趋势与突破观察",
        "内部策略人格",
        "寻找短线动量、突破和持续性，但仅作为观察证据。",
        "SCANNING",
        "动量观察期",
    ),
    AgentProfile(
        "ArbitrageSpecialist",
        "套利专家",
        "套利",
        "价差与成本覆盖",
        "内部策略人格",
        "观察价差、相关性、资金费率和成本覆盖是否足够。",
        "CHECKING_SPREAD",
        "价差评估期",
    ),
    AgentProfile(
        "ContrarianAnalyst",
        "逆向分析师",
        "逆向",
        "假突破与均值回归",
        "内部策略人格",
        "质疑拥挤交易和假突破，观察均值回归证据。",
        "QUESTIONING",
        "反向验证期",
    ),
    AgentProfile(
        "RiskSentinel",
        "风险哨兵",
        "风险",
        "风险否决与保护",
        "风险人格",
        "阻止风险不对称的执行候选，突出 veto、stale 与降级状态。",
        "MONITORING",
        "风险守门期",
    ),
    AgentProfile(
        "ChiefArbiter",
        "首席仲裁者",
        "仲裁",
        "最终裁决与冲突调停",
        "仲裁人格",
        "整合委员会证据，输出最终只读裁决摘要。",
        "ARBITRATING",
        "证据整合期",
    ),
)


PROFILE_BY_ID = {profile.agent_id: profile for profile in AGENT_PROFILES}

ALIASES = {
    "trader": "TraderAgent",
    "traderagent": "TraderAgent",
    "guardian": "ConservativeGuardian",
    "conservativeguardian": "ConservativeGuardian",
    "conservative_guardian": "ConservativeGuardian",
    "momentum": "MomentumScout",
    "momentumscout": "MomentumScout",
    "momentum_scout": "MomentumScout",
    "arbitrage": "ArbitrageSpecialist",
    "arbitragespecialist": "ArbitrageSpecialist",
    "arbitrage_specialist": "ArbitrageSpecialist",
    "contrarian": "ContrarianAnalyst",
    "contrariananalyst": "ContrarianAnalyst",
    "contrarian_analyst": "ContrarianAnalyst",
    "risk": "RiskSentinel",
    "risksentinel": "RiskSentinel",
    "risk_sentinel": "RiskSentinel",
    "arbiter": "ChiefArbiter",
    "chiefarbiter": "ChiefArbiter",
    "chief_arbiter": "ChiefArbiter",
}


def available_agent_profiles() -> list[AgentProfile]:
    return list(AGENT_PROFILES)


def agent_profiles_by_id() -> dict[str, AgentProfile]:
    return dict(PROFILE_BY_ID)


def get_agent_profile(agent_id: str | None) -> AgentProfile:
    normalized = normalize_agent_id(agent_id)
    return PROFILE_BY_ID.get(normalized, PROFILE_BY_ID["TraderAgent"])


def normalize_agent_id(value: object) -> str:
    text = str(value or "").strip()
    if text in PROFILE_BY_ID:
        return text
    key = text.replace(" ", "").replace("-", "_").lower()
    return ALIASES.get(key, "TraderAgent")


def infer_agent_id_from_payload(event_type: str, payload: dict[str, object]) -> str:
    for key in ("agent_id", "agent_name", "agent", "source_agent", "critic_agent_id", "target_agent_id"):
        if key in payload:
            inferred = normalize_agent_id(payload.get(key))
            if inferred != "TraderAgent" or str(payload.get(key) or "").lower() in {"trader", "traderagent"}:
                return inferred
    if event_type == "RISK_VETO":
        return "RiskSentinel"
    if event_type == "ARBITER_DECISION":
        return "ChiefArbiter"
    return "TraderAgent"
