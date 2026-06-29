import type { AgentPolicy } from "../schemas/AgentDecisionSchemas";
import { createCritique, createProposal } from "../schemas/AgentDecisionSchemas";

export class ArbitrageSpecialist implements AgentPolicy {
  readonly profile = {
    agent_id: "arbitrage_specialist" as const,
    agent_name: "ArbitrageSpecialist",
    role: "Focuses on spread, liquidity, correlation proxy, and market-neutral opportunity quality.",
    mind_bias: {
      risk_preference: 0.36,
      patience: 0.68,
      aggressiveness: 0.32,
      uncertainty_tolerance: 0.46
    }
  };

  propose(context: Parameters<AgentPolicy["propose"]>[0]) {
    const spreadClean = context.market.spreadBps <= 5;
    const regimeFit = context.perception.regimeType === "mean_reversion_favorable" || context.perception.regimeType === "transition_zone";
    const quality = context.perception.signalQuality;
    const action = regimeFit && spreadClean && quality > 0.56 ? "OBSERVE" : "WAIT";
    return createProposal(
      context,
      action,
      regimeFit ? 0.58 + quality * 0.22 : 0.36,
      spreadClean ? 0.28 : 0.52,
      regimeFit && spreadClean ? 0.22 : 0.06,
      action === "OBSERVE"
        ? "Market-neutral structure is interesting enough for shadow observation, not execution."
        : "Spread or stationarity proxy is not clean enough for arbitrage confidence.",
      [`regime:${context.perception.regimeType}`, `spread_bps:${context.market.spreadBps}`, `signal_quality:${quality}`],
      ["single_symbol_feed_is_only_a_proxy", "no_pair_execution_permission"]
    );
  }

  critique(context: Parameters<NonNullable<AgentPolicy["critique"]>>[0], proposals: Parameters<NonNullable<AgentPolicy["critique"]>>[1]) {
    return proposals
      .filter((proposal) => proposal.agent_id !== this.profile.agent_id && (proposal.proposal.action === "BUY" || proposal.proposal.action === "SELL"))
      .map((proposal) =>
        createCritique(
          context,
          proposal,
          context.market.spreadBps <= 5 ? 0.5 : 0.25,
          context.market.spreadBps > 7 ? 0.58 : 0.28,
          "Directional proposal needs spread and liquidity context before being treated as actionable.",
          context.market.spreadBps > 7 ? ["spread_too_wide"] : [],
          "Prefer shadow observation unless spread remains stable."
        )
      );
  }
}
