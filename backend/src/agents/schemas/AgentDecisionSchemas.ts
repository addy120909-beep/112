import type {
  AgentCritiquePayload,
  AgentProposalPayload,
  CouncilAction,
  MarketTickPayload,
  MindStatePayload,
  PerceptionPayload
} from "@mission-control/core";

export type AgentId =
  | "conservative_guardian"
  | "momentum_scout"
  | "arbitrage_specialist"
  | "contrarian_analyst"
  | "risk_sentinel"
  | "chief_arbiter";

export interface AgentMindBias {
  risk_preference: number;
  patience: number;
  aggressiveness: number;
  uncertainty_tolerance: number;
}

export interface AgentProfile {
  agent_id: AgentId;
  agent_name: string;
  role: string;
  mind_bias: AgentMindBias;
}

export interface AgentPerformanceSnapshot {
  voteWeight: number;
  regretScore: number;
  performanceScore: number;
  regimeFitScore: number;
}

export interface CouncilInputSnapshot {
  market: Readonly<MarketTickPayload>;
  perception: Readonly<PerceptionPayload>;
  mind: Readonly<MindStatePayload>;
  timestamp: number;
}

export interface AgentContext extends CouncilInputSnapshot {
  profile: AgentProfile;
  performance: AgentPerformanceSnapshot;
  memoryRefs: string[];
}

export interface AgentPolicy {
  profile: AgentProfile;
  propose(context: AgentContext): AgentProposalPayload | Promise<AgentProposalPayload>;
  critique?(context: AgentContext, proposals: AgentProposalPayload[]): AgentCritiquePayload[] | Promise<AgentCritiquePayload[]>;
}

export type AgentProposal = AgentProposalPayload;
export type AgentCritique = AgentCritiquePayload;
export type AgentAction = CouncilAction;

export const COUNCIL_ACTIONS: AgentAction[] = ["BUY", "SELL", "WAIT", "REDUCE_RISK", "OBSERVE"];

export const AGENT_THRESHOLDS = {
  lowSignalQuality: 0.42,
  highSignalQuality: 0.66,
  highVolatility: 0.018,
  thinVolumeRatio: 0.78,
  wideSpreadBps: 8,
  highConflict: 0.75,
  lowConsensus: 0.55,
  executionConsensus: 0.65,
  executionConfidence: 0.7,
  executionConflict: 0.6,
  riskVetoRiskScore: 0.74,
  riskVetoConfidenceRiskGap: 0.35,
  agentTimeoutMs: 120
} as const;

export function clamp01(value: number): number {
  if (!Number.isFinite(value)) {
    return 0;
  }
  return Math.max(0, Math.min(1, Number(value.toFixed(4))));
}

export function finite(value: number, fallback = 0): number {
  return Number.isFinite(value) ? Number(value.toFixed(4)) : fallback;
}

export function safeAction(action: unknown): AgentAction {
  return COUNCIL_ACTIONS.includes(action as AgentAction) ? (action as AgentAction) : "WAIT";
}

export function trendAction(perception: PerceptionPayload): AgentAction {
  if (perception.trendDirection === "up") {
    return "BUY";
  }
  if (perception.trendDirection === "down") {
    return "SELL";
  }
  return "OBSERVE";
}

export function opposingAction(action: AgentAction): AgentAction {
  if (action === "BUY") {
    return "SELL";
  }
  if (action === "SELL") {
    return "BUY";
  }
  return "WAIT";
}

export function createProposal(
  context: AgentContext,
  action: AgentAction,
  confidence: number,
  riskScore: number,
  expectedReward: number,
  reasoning: string,
  evidence: string[],
  invalidations: string[] = []
): AgentProposalPayload {
  return {
    agent_id: context.profile.agent_id,
    agent_name: context.profile.agent_name,
    role: context.profile.role,
    timestamp: context.timestamp,
    proposal: {
      action,
      symbol: context.market.symbol,
      confidence: clamp01(confidence),
      risk_score: clamp01(riskScore),
      expected_reward: finite(expectedReward),
      reasoning,
      evidence,
      invalidations
    },
    mind_bias: context.profile.mind_bias,
    memory_refs: context.memoryRefs
  };
}

export function createCritique(
  critic: AgentContext,
  target: AgentProposalPayload,
  agreementScore: number,
  objectionLevel: number,
  critique: string,
  riskFlags: string[],
  suggestedAdjustment: string
): AgentCritiquePayload {
  return {
    critic_agent_id: critic.profile.agent_id,
    target_agent_id: target.agent_id,
    timestamp: critic.timestamp,
    agreement_score: clamp01(agreementScore),
    objection_level: clamp01(objectionLevel),
    critique,
    risk_flags: riskFlags,
    suggested_adjustment: suggestedAdjustment
  };
}

export function validateAgentProposalOutput(proposal: AgentProposalPayload): string | null {
  if (!proposal.agent_id || !proposal.agent_name || !proposal.role) {
    return "missing_agent_identity";
  }
  if (!COUNCIL_ACTIONS.includes(proposal.proposal.action)) {
    return "invalid_agent_action";
  }
  if (!isUnit(proposal.proposal.confidence) || !isUnit(proposal.proposal.risk_score)) {
    return "agent_score_out_of_range";
  }
  if (!Number.isFinite(proposal.proposal.expected_reward)) {
    return "expected_reward_not_finite";
  }
  if (!proposal.proposal.reasoning.trim()) {
    return "missing_reasoning";
  }
  if (!Array.isArray(proposal.proposal.evidence) || !Array.isArray(proposal.proposal.invalidations)) {
    return "evidence_or_invalidations_not_array";
  }
  return null;
}

export function validateAgentCritiqueOutput(critique: AgentCritiquePayload): string | null {
  if (!critique.critic_agent_id || !critique.target_agent_id) {
    return "missing_critique_identity";
  }
  if (!isUnit(critique.agreement_score) || !isUnit(critique.objection_level)) {
    return "critique_score_out_of_range";
  }
  if (!critique.critique.trim()) {
    return "missing_critique_text";
  }
  if (!Array.isArray(critique.risk_flags)) {
    return "risk_flags_not_array";
  }
  return null;
}

function isUnit(value: number): boolean {
  return Number.isFinite(value) && value >= 0 && value <= 1;
}
