import type { AgentPolicy } from "../schemas/AgentDecisionSchemas";
import { createCritique, createProposal, opposingAction, trendAction } from "../schemas/AgentDecisionSchemas";

export class ContrarianAnalyst implements AgentPolicy {
  readonly profile = {
    agent_id: "contrarian_analyst" as const,
    agent_name: "ContrarianAnalyst",
    role: "Detects exhaustion, false breakout, and mean-reversion challenges to consensus.",
    mind_bias: {
      risk_preference: 0.4,
      patience: 0.6,
      aggressiveness: 0.42,
      uncertainty_tolerance: 0.64
    }
  };

  propose(context: Parameters<AgentPolicy["propose"]>[0]) {
    const overextended = context.perception.regimeType === "noise_dominated" || (context.market.volatility > 0.02 && context.perception.confidence < 0.55);
    const action = overextended ? opposingAction(trendAction(context.perception)) : "WAIT";
    return createProposal(
      context,
      action,
      overextended ? 0.58 : 0.44,
      overextended ? 0.48 : 0.34,
      overextended ? 0.18 : 0.07,
      overextended
        ? "Move looks overextended; contrarian view challenges the dominant direction in shadow mode."
        : "No strong exhaustion signal; wait and let other voices lead.",
      [`volatility:${context.market.volatility}`, `confidence:${context.perception.confidence}`, `regime:${context.perception.regimeType}`],
      ["contrarian_signal_requires_later_validation", "shadow_mode_only"]
    );
  }

  critique(context: Parameters<NonNullable<AgentPolicy["critique"]>>[0], proposals: Parameters<NonNullable<AgentPolicy["critique"]>>[1]) {
    return proposals
      .filter((proposal) => proposal.agent_id !== this.profile.agent_id && proposal.proposal.confidence > 0.65)
      .map((proposal) =>
        createCritique(
          context,
          proposal,
          0.48,
          Math.min(0.7, proposal.proposal.confidence * 0.6),
          "High-confidence proposals should explicitly handle false-breakout risk.",
          ["overconfidence_check"],
          "Lower confidence unless invalidations are clear."
        )
      );
  }
}
