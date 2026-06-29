import type { AgentProposalPayload, CouncilVotePayload, PerceptionPayload, RiskVetoPayload } from "@mission-control/core";
import { AgentPerformanceStore } from "../memory/AgentPerformanceStore";
import { clamp01 } from "../schemas/AgentDecisionSchemas";

export class VotingEngine {
  constructor(private readonly performance: AgentPerformanceStore) {}

  vote(
    councilId: string,
    timestamp: number,
    perception: PerceptionPayload,
    proposals: AgentProposalPayload[],
    conflictScore: number,
    riskVeto?: RiskVetoPayload
  ): CouncilVotePayload {
    const weightedByAction = new Map<string, number>();
    const votes = proposals.map((proposal) => {
      const performance = this.performance.snapshot(proposal.agent_id);
      const regimeFit = this.performance.regimeFit(proposal.agent_id, perception);
      const riskPenalty = 1 - proposal.proposal.risk_score * 0.45;
      const regretPenalty = 1 - performance.regretScore * 0.35;
      const stabilityFactor = 1 - conflictScore * 0.25;
      const weight = clamp01(
        proposal.proposal.confidence * 0.34 +
          performance.voteWeight * 0.24 +
          regimeFit * 0.18 +
          riskPenalty * 0.12 +
          regretPenalty * 0.07 +
          stabilityFactor * 0.05
      );
      weightedByAction.set(proposal.proposal.action, (weightedByAction.get(proposal.proposal.action) ?? 0) + weight);
      return {
        agent_id: proposal.agent_id,
        action: proposal.proposal.action,
        weight,
        confidence: proposal.proposal.confidence
      };
    });

    const totalWeight = [...weightedByAction.values()].reduce((sum, value) => sum + value, 0);
    const sorted = [...weightedByAction.entries()].sort((a, b) => b[1] - a[1]);
    const consensusAction = (sorted[0]?.[0] ?? "WAIT") as CouncilVotePayload["consensus_action"];
    const consensusScore = totalWeight > 0 ? clamp01((sorted[0]?.[1] ?? 0) / totalWeight) : 0;
    return {
      council_id: councilId,
      timestamp,
      votes,
      consensus_action: consensusAction,
      consensus_score: consensusScore,
      conflict_score: clamp01(conflictScore),
      risk_veto: riskVeto?.vetoed ?? false,
      veto_reason: riskVeto?.reason ?? null
    };
  }
}
