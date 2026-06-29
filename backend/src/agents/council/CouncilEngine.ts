import type {
  AgentLearningUpdatePayload,
  AgentMemoryWritePayload,
  AgentProposalPayload,
  MarketTickPayload,
  MindStatePayload,
  PerceptionPayload,
  RiskVetoPayload,
  StrategyVersionPayload
} from "@mission-control/core";
import { AgentPerformanceStore } from "../memory/AgentPerformanceStore";
import { AgentMemoryStore } from "../memory/AgentMemoryStore";
import { AgentRegistry } from "../runtime/AgentRegistry";
import { AgentRuntime } from "../runtime/AgentRuntime";
import { createCouncilSnapshot } from "../runtime/AgentContext";
import { AGENT_THRESHOLDS, clamp01 } from "../schemas/AgentDecisionSchemas";
import type { CouncilResult } from "../schemas/AgentEventSchemas";
import { ArbitrationEngine } from "./ArbitrationEngine";
import { ConflictScorer } from "./ConflictScorer";
import { DebateEngine } from "./DebateEngine";
import { ExecutionValidationLayer } from "./ExecutionValidationLayer";
import { VotingEngine } from "./VotingEngine";

export class CouncilEngine {
  private sequence = 0;
  private readonly registry = new AgentRegistry();
  private readonly runtime = new AgentRuntime();
  private readonly performance = new AgentPerformanceStore();
  private readonly memory = new AgentMemoryStore();
  private readonly conflictScorer = new ConflictScorer();
  private readonly debate = new DebateEngine();
  private readonly voting = new VotingEngine(this.performance);
  private readonly arbitration = new ArbitrationEngine();
  private readonly executionValidation = new ExecutionValidationLayer();
  private versionSequence = 0;

  async evaluate(market: MarketTickPayload, perception: PerceptionPayload, mind: MindStatePayload): Promise<CouncilResult> {
    this.sequence += 1;
    const councilId = `council_${this.sequence.toString().padStart(8, "0")}`;
    const snapshot = createCouncilSnapshot(market, perception, mind);
    const agents = this.registry.analyticalAgents();
    const proposalsResult = await this.runtime.collectProposals(
      agents,
      snapshot,
      (agentId) => this.performance.snapshot(agentId),
      (agentId) => this.memory.refs(agentId)
    );
    const critiquesResult = await this.runtime.collectCritiques(agents, proposalsResult.contexts, proposalsResult.proposals);
    const critiques = this.debate.order(critiquesResult.critiques);
    const conflict = this.conflictScorer.score(councilId, snapshot.timestamp, proposalsResult.proposals, critiques);
    const riskVeto = this.evaluateRiskVeto(councilId, snapshot.timestamp, proposalsResult.proposals, perception, mind);
    const vote = this.voting.vote(councilId, snapshot.timestamp, perception, proposalsResult.proposals, conflict.conflict_score, riskVeto);
    const arbiterDecision = this.arbitration.decide(councilId, snapshot.timestamp, proposalsResult.proposals, vote, riskVeto);
    const executionCandidate = this.executionValidation.validateShadowCandidate(councilId, arbiterDecision);
    const agentMemoryWrites = this.memoryWrites(councilId, proposalsResult.proposals, critiques);
    const agentLearningUpdates = this.learningUpdates(proposalsResult.proposals, arbiterDecision.final_action, perception);
    const strategyVersion = this.councilStrategyVersion(councilId, agentLearningUpdates);

    return {
      councilId,
      proposals: proposalsResult.proposals,
      critiques,
      conflict,
      vote,
      riskVeto,
      arbiterDecision,
      executionCandidate,
      agentMemoryWrites,
      agentLearningUpdates,
      strategyVersion,
      agentErrors: [...proposalsResult.errors, ...critiquesResult.errors]
    };
  }

  private evaluateRiskVeto(
    councilId: string,
    timestamp: number,
    proposals: AgentProposalPayload[],
    perception: PerceptionPayload,
    mind: MindStatePayload
  ): RiskVetoPayload {
    const sentinel = proposals.find((proposal) => proposal.agent_id === "risk_sentinel");
    if (!sentinel) {
      return {
        council_id: councilId,
        timestamp,
        vetoed: true,
        reason: "RiskSentinel missing; SAFE_MODE blocks council decision.",
        safety_fallback_action: "REDUCE_RISK",
        risk_flags: ["risk_sentinel_missing"]
      };
    }
    const maxRiskScore = Math.max(...proposals.map((proposal) => proposal.proposal.risk_score));
    const actionConfidence = Math.max(...proposals.filter((proposal) => proposal.proposal.action === "BUY" || proposal.proposal.action === "SELL").map((proposal) => proposal.proposal.confidence), 0);
    const riskGap = maxRiskScore - actionConfidence;
    const vetoed =
      sentinel.proposal.risk_score >= AGENT_THRESHOLDS.riskVetoRiskScore ||
      maxRiskScore >= 0.86 ||
      riskGap >= AGENT_THRESHOLDS.riskVetoConfidenceRiskGap ||
      mind.activeState === "RISK_OFF";
    const flags = [
      ...perception.riskSignals,
      sentinel.proposal.risk_score >= AGENT_THRESHOLDS.riskVetoRiskScore ? "sentinel_veto_risk" : "",
      maxRiskScore >= 0.86 ? "agent_max_risk_extreme" : "",
      riskGap >= AGENT_THRESHOLDS.riskVetoConfidenceRiskGap ? "risk_confidence_gap" : "",
      mind.activeState === "RISK_OFF" ? "mind_state_risk_off" : ""
    ].filter(Boolean);
    return {
      council_id: councilId,
      timestamp,
      vetoed,
      reason: vetoed ? `Risk veto active: ${flags.join(", ") || "unclassified_risk"}` : null,
      safety_fallback_action: maxRiskScore > 0.78 ? "REDUCE_RISK" : "WAIT",
      risk_flags: flags
    };
  }

  private memoryWrites(councilId: string, proposals: AgentProposalPayload[], critiques: CouncilResult["critiques"]): AgentMemoryWritePayload[] {
    return [
      ...proposals.map((proposal) => this.memory.rememberProposal(councilId, proposal)),
      ...critiques.map((critique) => this.memory.rememberCritique(councilId, critique))
    ];
  }

  private learningUpdates(
    proposals: AgentProposalPayload[],
    finalAction: CouncilResult["arbiterDecision"]["final_action"],
    perception: PerceptionPayload
  ): AgentLearningUpdatePayload[] {
    return proposals.map((proposal) => {
      const aligned = proposal.proposal.action === finalAction;
      const rewardScore = aligned ? proposal.proposal.confidence : proposal.proposal.confidence * 0.42;
      const regretScore = aligned ? 1 - proposal.proposal.confidence : Math.min(1, 0.35 + proposal.proposal.confidence * 0.35);
      const riskAdjustedScore = clamp01(rewardScore * (1 - proposal.proposal.risk_score * 0.5));
      return this.performance.update(
        proposal.agent_id,
        rewardScore,
        regretScore,
        riskAdjustedScore,
        this.performance.regimeFit(proposal.agent_id, perception)
      );
    });
  }

  private councilStrategyVersion(councilId: string, updates: AgentLearningUpdatePayload[]): StrategyVersionPayload {
    this.versionSequence += 1;
    const previousValues = Object.fromEntries(updates.map((update) => [update.agent_id, "previous_shadow_weight"]));
    const newValues = Object.fromEntries(updates.map((update) => [update.agent_id, update.updated_vote_weight]));
    const averageRiskAdjusted = updates.length > 0 ? updates.reduce((sum, update) => sum + update.risk_adjusted_score, 0) / updates.length : 0;
    return {
      version: `v4.2.${this.versionSequence}`,
      parentVersion: this.versionSequence === 1 ? "v4.1.x" : `v4.2.${this.versionSequence - 1}`,
      status: "shadow",
      parameters: {
        entryThreshold: 0.62,
        exitThreshold: 0.42,
        riskSensitivity: 0.55,
        volatilityFilter: 0.5,
        confidenceFloor: 0.5,
        regimeBias: {
          mean_reversion_favorable: 0.58,
          trend_favorable: 0.54,
          liquidity_thin: 0.22,
          transition_zone: 0.36,
          noise_dominated: 0.18,
          breakout_preparation: 0.44,
          unknown: 0.2
        }
      },
      changedParameters: {},
      reason: `Shadow council vote-weight calibration from ${councilId}.`,
      performanceDelta: Number((averageRiskAdjusted - 0.5).toFixed(4)),
      createdAt: new Date().toISOString(),
      executionApproved: false,
      change_type: "AGENT_WEIGHT_UPDATE",
      affected_agents: updates.map((update) => update.agent_id),
      previous_values: previousValues,
      new_values: newValues,
      performance_delta: Object.fromEntries(updates.map((update) => [update.agent_id, update.risk_adjusted_score])),
      approved_for_live: false
    };
  }
}
