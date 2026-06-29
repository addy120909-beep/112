import type { AgentProposalPayload, ArbiterDecisionPayload, CouncilVotePayload, RiskVetoPayload } from "@mission-control/core";
import { AGENT_THRESHOLDS, clamp01 } from "../schemas/AgentDecisionSchemas";

export class ArbitrationEngine {
  decide(
    councilId: string,
    timestamp: number,
    proposals: AgentProposalPayload[],
    vote: CouncilVotePayload,
    riskVeto: RiskVetoPayload
  ): ArbiterDecisionPayload {
    try {
      const aligned = proposals.filter((proposal) => proposal.proposal.action === vote.consensus_action);
      const dissenting = proposals.filter((proposal) => proposal.proposal.action !== vote.consensus_action);
      const averageConfidence = aligned.length > 0 ? aligned.reduce((sum, item) => sum + item.proposal.confidence, 0) / aligned.length : 0;
      let finalAction = vote.consensus_action;
      let confidence = clamp01(averageConfidence * 0.62 + vote.consensus_score * 0.38);

      if (riskVeto.vetoed) {
        finalAction = riskVeto.safety_fallback_action;
        confidence = Math.max(confidence, 0.72);
      } else if (vote.conflict_score > AGENT_THRESHOLDS.highConflict && !(confidence > 0.9 && maxRisk(aligned) < 0.35)) {
        finalAction = "WAIT";
        confidence = Math.min(confidence, 0.54);
      } else if (vote.consensus_score < AGENT_THRESHOLDS.lowConsensus) {
        finalAction = vote.consensus_action === "OBSERVE" ? "OBSERVE" : "WAIT";
        confidence = Math.min(confidence, 0.5);
      }

      const executionCandidate =
        !riskVeto.vetoed &&
        vote.consensus_score >= AGENT_THRESHOLDS.executionConsensus &&
        confidence >= AGENT_THRESHOLDS.executionConfidence &&
        vote.conflict_score <= AGENT_THRESHOLDS.executionConflict &&
        (finalAction === "BUY" || finalAction === "SELL");

      return {
        decision_id: `${councilId}:arbiter:${timestamp}`,
        timestamp,
        final_action: finalAction,
        symbol: proposals[0]?.proposal.symbol ?? null,
        confidence: clamp01(confidence),
        council_consensus: vote.consensus_score,
        internal_conflict: vote.conflict_score,
        risk_vetoed: riskVeto.vetoed,
        arbiter_reasoning: this.reasoning(finalAction, vote, riskVeto, executionCandidate),
        winning_agents: aligned.map((proposal) => proposal.agent_name),
        dissenting_agents: dissenting.map((proposal) => proposal.agent_name),
        execution_candidate: executionCandidate
      };
    } catch (error) {
      return {
        decision_id: `${councilId}:arbiter_fallback:${timestamp}`,
        timestamp,
        final_action: "WAIT",
        symbol: proposals[0]?.proposal.symbol ?? null,
        confidence: 0,
        council_consensus: 0,
        internal_conflict: 1,
        risk_vetoed: true,
        arbiter_reasoning: `ChiefArbiter fallback WAIT: ${error instanceof Error ? error.message : "unknown_error"}`,
        winning_agents: [],
        dissenting_agents: proposals.map((proposal) => proposal.agent_name),
        execution_candidate: false
      };
    }
  }

  private reasoning(finalAction: ArbiterDecisionPayload["final_action"], vote: CouncilVotePayload, riskVeto: RiskVetoPayload, executionCandidate: boolean): string {
    if (riskVeto.vetoed) {
      return `RiskSentinel vetoed the council. Final action is ${finalAction}; reason: ${riskVeto.reason}.`;
    }
    if (executionCandidate) {
      return "Council reached a shadow execution candidate, still blocked from live execution by promotion and validation gates.";
    }
    if (vote.conflict_score > AGENT_THRESHOLDS.highConflict) {
      return "Internal conflict is too high; arbiter defaults to waiting.";
    }
    if (vote.consensus_score < AGENT_THRESHOLDS.lowConsensus) {
      return "Consensus is too weak; arbiter keeps the system observational.";
    }
    return `Council converged on ${finalAction} as a shadow-only documentary decision.`;
  }
}

function maxRisk(proposals: AgentProposalPayload[]): number {
  return proposals.length === 0 ? 1 : Math.max(...proposals.map((proposal) => proposal.proposal.risk_score));
}
