export const EVENT_TYPES = [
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
  "UNKNOWN_EVENT"
] as const;

export type EventType = (typeof EVENT_TYPES)[number];

export type EventSource =
  | "market_data"
  | "perception_engine"
  | "mind_state_machine"
  | "decision_engine"
  | "outcome_simulator"
  | "memory_system"
  | "counterfactual_engine"
  | "learning_loop_engine"
  | "strategy_evolution_engine"
  | "promotion_gate"
  | "agent_runtime"
  | "council_engine"
  | "debate_engine"
  | "voting_engine"
  | "risk_sentinel"
  | "chief_arbiter"
  | "council_execution_bridge"
  | "agent_memory"
  | "agent_learning"
  | "stream_gateway"
  | "system";

export interface BaseEvent<TType extends EventType = EventType, TPayload = unknown> {
  id: string;
  timestamp: string;
  type: TType;
  source: EventSource;
  payload: TPayload;
}

export interface MarketTickPayload {
  symbol: string;
  price: number;
  markPrice: number;
  volume: number;
  volumeRatio: number;
  spreadBps: number;
  volatility: number;
  timestamp: string;
}

export interface PerceptionPayload {
  symbol: string;
  regimeType: "mean_reversion_favorable" | "trend_favorable" | "liquidity_thin" | "transition_zone" | "noise_dominated" | "breakout_preparation" | "unknown";
  trendDirection: "up" | "down" | "flat" | "unknown";
  signalQuality: number;
  confidence: number;
  riskSignals: string[];
  observations: string[];
}

export type MindState = "OBSERVING" | "WAITING" | "LEARNING" | "CONFUSED" | "EXECUTING" | "RECOVERY" | "RISK_OFF";

export interface MindStatePayload {
  previousState: MindState;
  activeState: MindState;
  trigger: string;
  stabilityScore: number;
  confidence: number;
  safeMode: boolean;
  reason: string;
}

export interface DecisionPayload {
  action: "WAIT" | "OBSERVE" | "RECORD_SAMPLE" | "EXPLAIN_RISK" | "EXECUTE_SIMULATED" | "RECOVER" | "RISK_OFF";
  confidence: number;
  reasoning: string;
  narrative?: string;
  timestamp: string;
  executionAllowed: boolean;
  evidence: string[];
}

export interface OutcomePayload {
  decisionAction: DecisionPayload["action"];
  symbol: string;
  simulated: boolean;
  profitOutcome: number;
  riskExposure: number;
  missedOpportunity: number;
  observationWindowMs: number;
  outcomeQuality: number;
  reason: string;
}

export interface MemoryWritePayload {
  memoryType: "episodic" | "pattern" | "behavioral" | "learning" | "failed_decision" | "corrected_pattern";
  key: string;
  summary: string;
  linkedEventIds: string[];
  importance: number;
}

export interface CounterfactualPayload {
  baseDecisionAction: string;
  ifTrade: {
    expectedOutcome: string;
    riskDelta: number;
  };
  ifWait: {
    expectedOutcome: string;
    riskDelta: number;
  };
  regretScore: number;
  conclusion: string;
}

export interface RewardPayload {
  trajectoryId: string;
  rewardScore: number;
  riskPenalty: number;
  stabilityScore: number;
  correctnessScore: number;
  missedOpportunityPenalty: number;
  finalScore: number;
  explanation: string;
}

export interface StrategyParameters {
  entryThreshold: number;
  exitThreshold: number;
  riskSensitivity: number;
  volatilityFilter: number;
  confidenceFloor: number;
  regimeBias: Record<PerceptionPayload["regimeType"], number>;
}

export interface StrategyVersionPayload {
  version: string;
  parentVersion: string | null;
  status: "shadow" | "candidate" | "validated" | "rejected";
  parameters: StrategyParameters;
  changedParameters: Partial<StrategyParameters>;
  reason: string;
  performanceDelta: number;
  createdAt: string;
  executionApproved: boolean;
  change_type?: "AGENT_WEIGHT_UPDATE" | "THRESHOLD_UPDATE" | "RISK_CALIBRATION" | "ARBITER_RULE_UPDATE";
  affected_agents?: string[];
  previous_values?: Record<string, unknown>;
  new_values?: Record<string, unknown>;
  performance_delta?: Record<string, unknown>;
  approved_for_live?: false;
}

export interface LearningUpdatePayload {
  trajectoryId: string;
  shadowMode: boolean;
  reward: RewardPayload;
  currentVersion: string;
  suggestedVersion: string;
  parameterDrift: Partial<StrategyParameters>;
  learningEvents: string[];
  failedDecision?: {
    action: DecisionPayload["action"];
    regretScore: number;
    correctedBehavior: string;
  };
  memoryInfluence: {
    perceptionWeightDelta: number;
    decisionConfidenceDelta: number;
    mindStabilityDelta: number;
  };
}

export interface PromotionGatePayload {
  version: string;
  approved: boolean;
  validationMode: "shadow";
  consistentRewardImprovement: boolean;
  reducedRegretScore: boolean;
  stableMindStateTransitions: boolean;
  reason: string;
}

export type CouncilAction = "BUY" | "SELL" | "WAIT" | "REDUCE_RISK" | "OBSERVE";

export interface AgentProposalPayload {
  agent_id: string;
  agent_name: string;
  role: string;
  timestamp: number;
  proposal: {
    action: CouncilAction;
    symbol: string | null;
    confidence: number;
    risk_score: number;
    expected_reward: number;
    reasoning: string;
    evidence: string[];
    invalidations: string[];
  };
  mind_bias: {
    risk_preference: number;
    patience: number;
    aggressiveness: number;
    uncertainty_tolerance: number;
  };
  memory_refs: string[];
}

export interface AgentCritiquePayload {
  critic_agent_id: string;
  target_agent_id: string;
  timestamp: number;
  agreement_score: number;
  objection_level: number;
  critique: string;
  risk_flags: string[];
  suggested_adjustment: string;
}

export interface CouncilVotePayload {
  council_id: string;
  timestamp: number;
  votes: Array<{
    agent_id: string;
    action: CouncilAction;
    weight: number;
    confidence: number;
  }>;
  consensus_action: CouncilAction;
  consensus_score: number;
  conflict_score: number;
  risk_veto: boolean;
  veto_reason: string | null;
}

export interface CouncilConflictPayload {
  council_id: string;
  timestamp: number;
  conflict_score: number;
  disagreeing_agents: string[];
  reasons: string[];
}

export interface RiskVetoPayload {
  council_id: string;
  timestamp: number;
  vetoed: boolean;
  reason: string | null;
  safety_fallback_action: Extract<CouncilAction, "WAIT" | "REDUCE_RISK">;
  risk_flags: string[];
}

export interface ArbiterDecisionPayload {
  decision_id: string;
  timestamp: number;
  final_action: CouncilAction;
  symbol: string | null;
  confidence: number;
  council_consensus: number;
  internal_conflict: number;
  risk_vetoed: boolean;
  arbiter_reasoning: string;
  winning_agents: string[];
  dissenting_agents: string[];
  execution_candidate: boolean;
}

export interface ExecutionCandidatePayload {
  candidate_id: string;
  decision_id: string;
  timestamp: number;
  symbol: string | null;
  action: CouncilAction;
  shadow_mode: true;
  approved_for_live: false;
  validation_status: "blocked_shadow_mode" | "blocked_risk_veto" | "blocked_safe_promotion_gate" | "invalid";
  required_gates: string[];
  reason: string;
}

export interface ExecutionGateResult {
  gate: string;
  passed: boolean;
  reason: string;
}

export interface ExecutionIntentPayload {
  intent_id: string;
  candidate_id: string;
  decision_id: string;
  created_at: string;
  candidate_timestamp: number;
  stage: "stage_1_dry_run";
  mode: "dry_run";
  symbol: string | null;
  action: CouncilAction;
  dry_run: true;
  execution_allowed: false;
  approved_for_live: false;
  status:
    | "recorded_dry_run"
    | "rejected"
    | "blocked_disabled"
    | "blocked_kill_switch"
    | "blocked_invalid_candidate"
    | "blocked_unapproved_candidate"
    | "blocked_duplicate_candidate"
    | "blocked_unsupported_mode"
    | "blocked_unsupported_action";
  rejection_reason: string | null;
  idempotency_key: string;
  audit_path: string;
  gate_results: ExecutionGateResult[];
  source_candidate: {
    validation_status: ExecutionCandidatePayload["validation_status"];
    shadow_mode: true;
    approved_for_live: false;
    reason: string;
  };
  risk_controls: {
    bridge_enabled: boolean;
    kill_switch_active: boolean;
    human_approval_required: true;
    okx_call_allowed: false;
    trade_engine_call_allowed: false;
  };
}

export interface AgentMemoryWritePayload {
  agent_id: string;
  memory_type: "episodic" | "proposal_history" | "critique_history" | "regret_history" | "performance" | "regime_success";
  key: string;
  summary: string;
  linked_event_ids: string[];
  importance: number;
}

export interface AgentLearningUpdatePayload {
  agent_id: string;
  reward_score: number;
  regret_score: number;
  proposal_accuracy: number;
  risk_adjusted_score: number;
  regime_fit_score: number;
  updated_vote_weight: number;
}

export interface AgentErrorPayload {
  agent_id: string;
  agent_name: string;
  stage: "proposal" | "critique" | "vote" | "veto" | "arbitration" | "memory" | "learning";
  message: string;
  recoverable: boolean;
  fallback_action: CouncilAction | "SAFE_MODE";
}

export interface SystemErrorPayload {
  message: string;
  recoverable: boolean;
  originalType?: string;
}

export type MissionEvent =
  | BaseEvent<"MARKET_TICK", MarketTickPayload>
  | BaseEvent<"PERCEPTION_UPDATE", PerceptionPayload>
  | BaseEvent<"MIND_STATE_UPDATE", MindStatePayload>
  | BaseEvent<"DECISION_EVENT", DecisionPayload>
  | BaseEvent<"OUTCOME_EVENT", OutcomePayload>
  | BaseEvent<"MEMORY_WRITE", MemoryWritePayload>
  | BaseEvent<"COUNTERFACTUAL_EVENT", CounterfactualPayload>
  | BaseEvent<"LEARNING_UPDATE", LearningUpdatePayload>
  | BaseEvent<"STRATEGY_VERSION_EVENT", StrategyVersionPayload>
  | BaseEvent<"PROMOTION_GATE_EVENT", PromotionGatePayload>
  | BaseEvent<"AGENT_PROPOSAL", AgentProposalPayload>
  | BaseEvent<"AGENT_CRITIQUE", AgentCritiquePayload>
  | BaseEvent<"COUNCIL_VOTE", CouncilVotePayload>
  | BaseEvent<"COUNCIL_CONFLICT_UPDATE", CouncilConflictPayload>
  | BaseEvent<"RISK_VETO", RiskVetoPayload>
  | BaseEvent<"ARBITER_DECISION", ArbiterDecisionPayload>
  | BaseEvent<"EXECUTION_CANDIDATE", ExecutionCandidatePayload>
  | BaseEvent<"EXECUTION_INTENT", ExecutionIntentPayload>
  | BaseEvent<"AGENT_MEMORY_WRITE", AgentMemoryWritePayload>
  | BaseEvent<"AGENT_LEARNING_UPDATE", AgentLearningUpdatePayload>
  | BaseEvent<"AGENT_ERROR", AgentErrorPayload>
  | BaseEvent<"SYSTEM_ERROR", SystemErrorPayload>
  | BaseEvent<"CLIENT_SUBSCRIBED", { clientId: string; eventTypes: EventType[] }>
  | BaseEvent<"UNKNOWN_EVENT", SystemErrorPayload>;

export function createEvent<TType extends EventType, TPayload>(
  type: TType,
  source: EventSource,
  payload: TPayload
): BaseEvent<TType, TPayload> {
  return {
    id: createId(),
    timestamp: new Date().toISOString(),
    type,
    source,
    payload
  };
}

export function isKnownEventType(type: string): type is EventType {
  return EVENT_TYPES.includes(type as EventType);
}

function createId(): string {
  const cryptoApi = globalThis.crypto as Crypto | undefined;
  if (cryptoApi?.randomUUID) {
    return cryptoApi.randomUUID();
  }
  return `evt_${Date.now()}_${Math.random().toString(16).slice(2)}`;
}
