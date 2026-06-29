import { EVENT_TYPES, MissionEvent, isKnownEventType } from "./events";

export interface ValidationResult {
  ok: boolean;
  error?: string;
}

export function validateEvent(event: unknown): ValidationResult {
  if (!event || typeof event !== "object") {
    return { ok: false, error: "event_not_object" };
  }
  const candidate = event as Partial<MissionEvent>;
  if (!candidate.id || typeof candidate.id !== "string") {
    return { ok: false, error: "missing_event_id" };
  }
  if (!candidate.timestamp || typeof candidate.timestamp !== "string") {
    return { ok: false, error: "missing_timestamp" };
  }
  if (!candidate.type || typeof candidate.type !== "string") {
    return { ok: false, error: "missing_event_type" };
  }
  if (!isKnownEventType(candidate.type)) {
    return { ok: false, error: `unknown_event_type:${candidate.type}` };
  }
  if (!candidate.source || typeof candidate.source !== "string") {
    return { ok: false, error: "missing_source" };
  }
  if (!("payload" in candidate)) {
    return { ok: false, error: "missing_payload" };
  }
  const payloadValidation = validatePayload(candidate as MissionEvent);
  if (!payloadValidation.ok) {
    return payloadValidation;
  }
  return { ok: true };
}

export function supportedEventTypes(): readonly string[] {
  return EVENT_TYPES;
}

function validatePayload(event: MissionEvent): ValidationResult {
  if (!event.payload || typeof event.payload !== "object") {
    return event.type.startsWith("AGENT_") || event.type.startsWith("COUNCIL_") || event.type === "RISK_VETO" || event.type === "ARBITER_DECISION" || event.type === "EXECUTION_CANDIDATE" || event.type === "EXECUTION_INTENT"
      ? { ok: false, error: "payload_not_object" }
      : { ok: true };
  }
  const payload = event.payload as Record<string, unknown>;
  if (event.type === "AGENT_PROPOSAL") {
    return validateAgentProposal(payload);
  }
  if (event.type === "AGENT_CRITIQUE") {
    return validateAgentCritique(payload);
  }
  if (event.type === "COUNCIL_VOTE") {
    return validateCouncilVote(payload);
  }
  if (event.type === "RISK_VETO") {
    return typeof payload.vetoed === "boolean" ? { ok: true } : { ok: false, error: "invalid_risk_veto_payload" };
  }
  if (event.type === "ARBITER_DECISION") {
    return validateArbiterDecision(payload);
  }
  if (event.type === "EXECUTION_CANDIDATE") {
    if (payload.shadow_mode !== true || payload.approved_for_live !== false) {
      return { ok: false, error: "execution_candidate_must_be_shadow_blocked" };
    }
  }
  if (event.type === "EXECUTION_INTENT") {
    return validateExecutionIntent(payload);
  }
  return { ok: true };
}

function validateAgentProposal(payload: Record<string, unknown>): ValidationResult {
  const proposal = payload.proposal as Record<string, unknown> | undefined;
  if (!proposal) {
    return { ok: false, error: "missing_agent_proposal" };
  }
  if (!isCouncilAction(proposal.action)) {
    return { ok: false, error: "invalid_agent_action" };
  }
  if (!isUnitNumber(proposal.confidence) || !isUnitNumber(proposal.risk_score)) {
    return { ok: false, error: "agent_score_out_of_range" };
  }
  if (typeof proposal.expected_reward !== "number" || !Number.isFinite(proposal.expected_reward)) {
    return { ok: false, error: "invalid_expected_reward" };
  }
  if (typeof proposal.reasoning !== "string" || proposal.reasoning.trim().length === 0) {
    return { ok: false, error: "missing_agent_reasoning" };
  }
  if (!Array.isArray(proposal.evidence) || !Array.isArray(proposal.invalidations)) {
    return { ok: false, error: "invalid_agent_evidence_arrays" };
  }
  return { ok: true };
}

function validateAgentCritique(payload: Record<string, unknown>): ValidationResult {
  if (!isUnitNumber(payload.agreement_score) || !isUnitNumber(payload.objection_level)) {
    return { ok: false, error: "critique_score_out_of_range" };
  }
  if (typeof payload.critique !== "string" || payload.critique.trim().length === 0) {
    return { ok: false, error: "missing_critique" };
  }
  if (!Array.isArray(payload.risk_flags)) {
    return { ok: false, error: "invalid_critique_risk_flags" };
  }
  return { ok: true };
}

function validateCouncilVote(payload: Record<string, unknown>): ValidationResult {
  if (!isCouncilAction(payload.consensus_action)) {
    return { ok: false, error: "invalid_consensus_action" };
  }
  if (!isUnitNumber(payload.consensus_score) || !isUnitNumber(payload.conflict_score)) {
    return { ok: false, error: "council_vote_score_out_of_range" };
  }
  if (!Array.isArray(payload.votes)) {
    return { ok: false, error: "missing_council_votes" };
  }
  return { ok: true };
}

function validateArbiterDecision(payload: Record<string, unknown>): ValidationResult {
  if (!isCouncilAction(payload.final_action)) {
    return { ok: false, error: "invalid_arbiter_action" };
  }
  if (!isUnitNumber(payload.confidence) || !isUnitNumber(payload.council_consensus) || !isUnitNumber(payload.internal_conflict)) {
    return { ok: false, error: "arbiter_score_out_of_range" };
  }
  if (payload.risk_vetoed === true && payload.final_action !== "WAIT" && payload.final_action !== "REDUCE_RISK") {
    return { ok: false, error: "risk_veto_requires_safe_action" };
  }
  if (payload.risk_vetoed === true && payload.execution_candidate === true) {
    return { ok: false, error: "risk_veto_blocks_execution_candidate" };
  }
  return { ok: true };
}

function validateExecutionIntent(payload: Record<string, unknown>): ValidationResult {
  if (payload.stage !== "stage_1_dry_run" || payload.mode !== "dry_run") {
    return { ok: false, error: "execution_intent_must_be_stage_1_dry_run" };
  }
  if (payload.dry_run !== true || payload.execution_allowed !== false || payload.approved_for_live !== false) {
    return { ok: false, error: "execution_intent_must_be_blocked_dry_run" };
  }
  if (!isCouncilAction(payload.action)) {
    return { ok: false, error: "invalid_execution_intent_action" };
  }
  if (typeof payload.intent_id !== "string" || payload.intent_id.trim().length === 0) {
    return { ok: false, error: "missing_execution_intent_id" };
  }
  if (typeof payload.candidate_id !== "string" || payload.candidate_id.trim().length === 0) {
    return { ok: false, error: "missing_execution_intent_candidate_id" };
  }
  if (!Array.isArray(payload.gate_results)) {
    return { ok: false, error: "missing_execution_intent_gate_results" };
  }
  const riskControls = payload.risk_controls as Record<string, unknown> | undefined;
  if (!riskControls || riskControls.okx_call_allowed !== false || riskControls.trade_engine_call_allowed !== false) {
    return { ok: false, error: "execution_intent_forbids_order_calls" };
  }
  return { ok: true };
}

function isCouncilAction(action: unknown): boolean {
  return action === "BUY" || action === "SELL" || action === "WAIT" || action === "REDUCE_RISK" || action === "OBSERVE";
}

function isUnitNumber(value: unknown): boolean {
  return typeof value === "number" && Number.isFinite(value) && value >= 0 && value <= 1;
}
