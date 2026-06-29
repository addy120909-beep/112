import type { AgentPolicy } from "../schemas/AgentDecisionSchemas";
import { AGENT_THRESHOLDS, createCritique, createProposal } from "../schemas/AgentDecisionSchemas";

export class ConservativeGuardian implements AgentPolicy {
  readonly profile = {
    agent_id: "conservative_guardian" as const,
    agent_name: "ConservativeGuardian",
    role: "Prioritizes capital preservation and prefers waiting when risk is unclear.",
    mind_bias: {
      risk_preference: 0.12,
      patience: 0.92,
      aggressiveness: 0.08,
      uncertainty_tolerance: 0.22
    }
  };

  propose(context: Parameters<AgentPolicy["propose"]>[0]) {
    const riskFlags = context.perception.riskSignals.length;
    const liquidityRisk = context.market.volumeRatio < AGENT_THRESHOLDS.thinVolumeRatio || context.market.spreadBps > AGENT_THRESHOLDS.wideSpreadBps;
    const volatilityRisk = context.market.volatility > AGENT_THRESHOLDS.highVolatility;
    const riskScore = Math.min(1, riskFlags * 0.22 + (liquidityRisk ? 0.28 : 0) + (volatilityRisk ? 0.25 : 0) + (1 - context.mind.stabilityScore) * 0.22);
    if (riskScore > 0.58 || context.mind.activeState === "RISK_OFF") {
      return createProposal(
        context,
        "REDUCE_RISK",
        0.74,
        riskScore,
        0.08,
        "Risk posture is not clean enough; capital preservation has priority.",
        [`risk_flags:${riskFlags}`, `volatility:${context.market.volatility}`, `spread_bps:${context.market.spreadBps}`],
        ["no_human_approval_for_execution", "shadow_mode_only"]
      );
    }
    return createProposal(
      context,
      "WAIT",
      0.62,
      riskScore,
      0.12,
      "Risk is acceptable for observation, but not strong enough to support action.",
      [`mind_stability:${context.mind.stabilityScore}`, `signal_quality:${context.perception.signalQuality}`],
      ["guardian_requires_clear_reward_edge"]
    );
  }

  critique(context: Parameters<NonNullable<AgentPolicy["critique"]>>[0], proposals: Parameters<NonNullable<AgentPolicy["critique"]>>[1]) {
    return proposals
      .filter((proposal) => proposal.agent_id !== this.profile.agent_id && (proposal.proposal.action === "BUY" || proposal.proposal.action === "SELL"))
      .map((proposal) =>
        createCritique(
          context,
          proposal,
          Math.max(0, 1 - proposal.proposal.risk_score),
          proposal.proposal.risk_score,
          "Action proposal carries execution-like intent; guardian requests a safer shadow interpretation.",
          proposal.proposal.risk_score > 0.5 ? ["proposal_risk_high"] : [],
          "Downgrade to WAIT unless consensus and RiskSentinel remain clean."
        )
      );
  }
}
