import assert from "node:assert/strict";
import { createEvent, validateEvent, EventBus, type AgentProposalPayload, type CouncilAction } from "@mission-control/core";
import { CouncilEngine } from "./council/CouncilEngine";
import { ArbitrationEngine } from "./council/ArbitrationEngine";
import { AgentRuntime } from "./runtime/AgentRuntime";
import type { AgentPolicy } from "./schemas/AgentDecisionSchemas";
import { createCouncilSnapshot } from "./runtime/AgentContext";

async function main(): Promise<void> {
  await eachAgentReturnsValidProposal();
  invalidAgentOutputIsRejected();
  await agentTimeoutDoesNotCrashCouncil();
  await riskSentinelVetoBlocksExecutionCandidate();
  highConflictForcesWait();
  lowConsensusForcesWait();
  malformedEventDoesNotCrashBus();
  await learningUpdatesAgentVoteWeightsOnly();
  executionIntentValidationKeepsDryRunBlocked();
  console.log("Council self-test passed.");
}

async function eachAgentReturnsValidProposal(): Promise<void> {
  const council = new CouncilEngine();
  const result = await council.evaluate(sampleMarket(), samplePerception(), sampleMind());
  assert.ok(result.proposals.length >= 5);
  for (const proposal of result.proposals) {
    const event = createEvent("AGENT_PROPOSAL", "agent_runtime", proposal);
    assert.equal(validateEvent(event).ok, true, proposal.agent_id);
  }
}

function invalidAgentOutputIsRejected(): void {
  const bad: AgentProposalPayload = {
    ...validProposal("bad_agent", "BUY"),
    proposal: {
      ...validProposal("bad_agent", "BUY").proposal,
      confidence: 1.8
    }
  };
  const event = createEvent("AGENT_PROPOSAL", "agent_runtime", bad);
  assert.equal(validateEvent(event).ok, false);
}

async function agentTimeoutDoesNotCrashCouncil(): Promise<void> {
  const runtime = new AgentRuntime();
  const slow: AgentPolicy = {
    profile: {
      agent_id: "momentum_scout",
      agent_name: "SlowAgent",
      role: "Test timeout agent",
      mind_bias: { risk_preference: 0.5, patience: 0.5, aggressiveness: 0.5, uncertainty_tolerance: 0.5 }
    },
    propose: () => new Promise<AgentProposalPayload>((resolve) => setTimeout(() => resolve(validProposal("momentum_scout", "BUY")), 500))
  };
  const snapshot = createCouncilSnapshot(sampleMarket(), samplePerception(), sampleMind());
  const result = await runtime.collectProposals([slow], snapshot, () => ({
    voteWeight: 0.5,
    regretScore: 0.2,
    performanceScore: 0.5,
    regimeFitScore: 0.5
  }), () => []);
  assert.equal(result.errors.length, 1);
  assert.equal(result.proposals[0].proposal.action, "WAIT");
}

async function riskSentinelVetoBlocksExecutionCandidate(): Promise<void> {
  const council = new CouncilEngine();
  const result = await council.evaluate(
    { ...sampleMarket(), volatility: 0.04, spreadBps: 14, volumeRatio: 0.3 },
    { ...samplePerception(), riskSignals: ["liquidity_thin", "volatility_high"], signalQuality: 0.25 },
    { ...sampleMind(), activeState: "RISK_OFF", stabilityScore: 0.2 }
  );
  assert.equal(result.riskVeto.vetoed, true);
  assert.equal(result.arbiterDecision.execution_candidate, false);
  assert.equal(result.executionCandidate, undefined);
}

function highConflictForcesWait(): void {
  const arbiter = new ArbitrationEngine();
  const riskVeto = {
    council_id: "c",
    timestamp: 1,
    vetoed: false,
    reason: null,
    safety_fallback_action: "WAIT" as const,
    risk_flags: []
  };
  const decision = arbiter.decide("c", 1, [validProposal("a", "BUY"), validProposal("b", "SELL")], {
    council_id: "c",
    timestamp: 1,
    votes: [],
    consensus_action: "BUY",
    consensus_score: 0.7,
    conflict_score: 0.9,
    risk_veto: false,
    veto_reason: null
  }, riskVeto);
  assert.equal(decision.final_action, "WAIT");
}

function lowConsensusForcesWait(): void {
  const arbiter = new ArbitrationEngine();
  const riskVeto = {
    council_id: "c",
    timestamp: 1,
    vetoed: false,
    reason: null,
    safety_fallback_action: "WAIT" as const,
    risk_flags: []
  };
  const decision = arbiter.decide("c", 1, [validProposal("a", "BUY")], {
    council_id: "c",
    timestamp: 1,
    votes: [],
    consensus_action: "BUY",
    consensus_score: 0.4,
    conflict_score: 0.2,
    risk_veto: false,
    veto_reason: null
  }, riskVeto);
  assert.equal(decision.final_action, "WAIT");
}

function malformedEventDoesNotCrashBus(): void {
  const bus = new EventBus();
  const accepted = bus.publish({ id: "", timestamp: "", type: "NOT_REAL", source: "system", payload: {} } as never);
  assert.equal(accepted.type, "UNKNOWN_EVENT");
}

async function learningUpdatesAgentVoteWeightsOnly(): Promise<void> {
  const council = new CouncilEngine();
  const result = await council.evaluate(sampleMarket(), samplePerception(), sampleMind());
  assert.ok(result.agentLearningUpdates.length > 0);
  assert.equal(result.strategyVersion.change_type, "AGENT_WEIGHT_UPDATE");
  assert.equal(result.strategyVersion.executionApproved, false);
  assert.equal(result.strategyVersion.approved_for_live, false);
  assert.deepEqual(result.strategyVersion.changedParameters, {});
}

function executionIntentValidationKeepsDryRunBlocked(): void {
  const event = createEvent("EXECUTION_INTENT", "council_execution_bridge", {
    intent_id: "dry_intent_test",
    candidate_id: "candidate_test",
    decision_id: "decision_test",
    created_at: new Date().toISOString(),
    candidate_timestamp: Date.now(),
    stage: "stage_1_dry_run",
    mode: "dry_run",
    symbol: "BTC-USDT-SWAP",
    action: "BUY",
    dry_run: true,
    execution_allowed: false,
    approved_for_live: false,
    status: "recorded_dry_run",
    rejection_reason: null,
    idempotency_key: "stage1:candidate_test",
    audit_path: "reports/council_execution/dry_run_intents.jsonl",
    gate_results: [{ gate: "NoOrderCalls", passed: true, reason: "passed" }],
    source_candidate: {
      validation_status: "blocked_shadow_mode",
      shadow_mode: true,
      approved_for_live: false,
      reason: "Shadow execution candidate only."
    },
    risk_controls: {
      bridge_enabled: true,
      kill_switch_active: false,
      human_approval_required: true,
      okx_call_allowed: false,
      trade_engine_call_allowed: false
    }
  });
  assert.equal(validateEvent(event).ok, true);

  const badEvent = createEvent("EXECUTION_INTENT", "council_execution_bridge", {
    ...event.payload,
    execution_allowed: true
  });
  assert.equal(validateEvent(badEvent).ok, false);
}

function validProposal(agentId: string, action: CouncilAction): AgentProposalPayload {
  return {
    agent_id: agentId,
    agent_name: agentId,
    role: "test",
    timestamp: Date.now(),
    proposal: {
      action,
      symbol: "BTC-USDT",
      confidence: 0.8,
      risk_score: 0.2,
      expected_reward: 0.1,
      reasoning: "test reasoning",
      evidence: ["test"],
      invalidations: []
    },
    mind_bias: {
      risk_preference: 0.5,
      patience: 0.5,
      aggressiveness: 0.5,
      uncertainty_tolerance: 0.5
    },
    memory_refs: []
  };
}

function sampleMarket() {
  return {
    symbol: "BTC-USDT",
    price: 61000,
    markPrice: 60998,
    volume: 1200,
    volumeRatio: 1.1,
    spreadBps: 3,
    volatility: 0.012,
    timestamp: new Date().toISOString()
  };
}

function samplePerception() {
  return {
    symbol: "BTC-USDT",
    regimeType: "breakout_preparation" as const,
    trendDirection: "up" as const,
    signalQuality: 0.7,
    confidence: 0.72,
    riskSignals: [],
    observations: ["test"]
  };
}

function sampleMind() {
  return {
    previousState: "OBSERVING" as const,
    activeState: "OBSERVING" as const,
    trigger: "test",
    stabilityScore: 0.76,
    confidence: 0.7,
    safeMode: false,
    reason: "test"
  };
}

void main().catch((error) => {
  console.error(error);
  process.exit(1);
});
