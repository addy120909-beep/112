import type { AgentPolicy } from "../schemas/AgentDecisionSchemas";
import { AGENT_THRESHOLDS, createCritique, createProposal, trendAction } from "../schemas/AgentDecisionSchemas";

export class MomentumScout implements AgentPolicy {
  readonly profile = {
    agent_id: "momentum_scout" as const,
    agent_name: "MomentumScout",
    role: "Detects trend continuation and breakout preparation.",
    mind_bias: {
      risk_preference: 0.52,
      patience: 0.38,
      aggressiveness: 0.7,
      uncertainty_tolerance: 0.58
    }
  };

  propose(context: Parameters<AgentPolicy["propose"]>[0]) {
    const trendAligned = context.perception.regimeType === "trend_favorable" || context.perception.regimeType === "breakout_preparation";
    const hasDirection = context.perception.trendDirection === "up" || context.perception.trendDirection === "down";
    const cleanEnough = context.perception.signalQuality > 0.48 && context.market.volumeRatio >= 0.85;
    const action = trendAligned && hasDirection && cleanEnough ? trendAction(context.perception) : "OBSERVE";
    const confidence = trendAligned ? 0.48 + context.perception.confidence * 0.34 + context.market.volumeRatio * 0.08 : 0.38;
    const riskScore = context.market.volatility > AGENT_THRESHOLDS.highVolatility ? 0.55 : 0.34;
    return createProposal(
      context,
      action,
      confidence,
      riskScore,
      action === "OBSERVE" ? 0.1 : 0.28,
      action === "OBSERVE"
        ? "Momentum signs are not confirmed enough; continue observing the breakout story."
        : "Momentum regime and direction are aligned, so this becomes a shadow action proposal.",
      [`regime:${context.perception.regimeType}`, `trend:${context.perception.trendDirection}`, `volume_ratio:${context.market.volumeRatio}`],
      action === "OBSERVE" ? ["missing_confirmed_momentum"] : ["shadow_mode_only", "requires_risk_sentinel_clearance"]
    );
  }

  critique(context: Parameters<NonNullable<AgentPolicy["critique"]>>[0], proposals: Parameters<NonNullable<AgentPolicy["critique"]>>[1]) {
    return proposals
      .filter((proposal) => proposal.agent_id !== this.profile.agent_id && proposal.proposal.action === "WAIT" && context.perception.regimeType === "breakout_preparation")
      .map((proposal) =>
        createCritique(
          context,
          proposal,
          0.42,
          0.36,
          "Waiting may miss an early trend sample during breakout preparation.",
          ["missed_momentum_sample"],
          "Keep it shadow-only but record the directional hypothesis."
        )
      );
  }
}
