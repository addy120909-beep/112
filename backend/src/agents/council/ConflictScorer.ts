import type { AgentCritiquePayload, AgentProposalPayload, CouncilConflictPayload } from "@mission-control/core";
import { clamp01 } from "../schemas/AgentDecisionSchemas";

export class ConflictScorer {
  score(councilId: string, timestamp: number, proposals: AgentProposalPayload[], critiques: AgentCritiquePayload[]): CouncilConflictPayload {
    const actionCounts = new Map<string, number>();
    for (const proposal of proposals) {
      actionCounts.set(proposal.proposal.action, (actionCounts.get(proposal.proposal.action) ?? 0) + 1);
    }
    const maxAgreement = Math.max(1, ...actionCounts.values());
    const diversity = proposals.length > 0 ? 1 - maxAgreement / proposals.length : 0;
    const critiquePressure = critiques.length > 0 ? average(critiques.map((critique) => critique.objection_level)) : 0;
    const riskSpread = proposals.length > 0 ? max(proposals.map((proposal) => proposal.proposal.risk_score)) - min(proposals.map((proposal) => proposal.proposal.risk_score)) : 0;
    const conflictScore = clamp01(diversity * 0.48 + critiquePressure * 0.34 + riskSpread * 0.18);
    const winningAction = [...actionCounts.entries()].sort((a, b) => b[1] - a[1])[0]?.[0];
    const disagreeingAgents = proposals.filter((proposal) => proposal.proposal.action !== winningAction).map((proposal) => proposal.agent_name);
    const reasons = [
      `action_diversity:${diversity.toFixed(4)}`,
      `critique_pressure:${critiquePressure.toFixed(4)}`,
      `risk_spread:${riskSpread.toFixed(4)}`
    ];
    return {
      council_id: councilId,
      timestamp,
      conflict_score: conflictScore,
      disagreeing_agents: disagreeingAgents,
      reasons
    };
  }
}

function average(values: number[]): number {
  return values.length === 0 ? 0 : values.reduce((sum, value) => sum + value, 0) / values.length;
}

function max(values: number[]): number {
  return values.length === 0 ? 0 : Math.max(...values);
}

function min(values: number[]): number {
  return values.length === 0 ? 0 : Math.min(...values);
}
