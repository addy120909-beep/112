import type { AgentPolicy } from "../schemas/AgentDecisionSchemas";
import { createProposal } from "../schemas/AgentDecisionSchemas";

export class ChiefArbiter implements AgentPolicy {
  readonly profile = {
    agent_id: "chief_arbiter" as const,
    agent_name: "ChiefArbiter",
    role: "Synthesizes proposals, critiques, votes, and risk veto. It does not analyze raw market directly.",
    mind_bias: {
      risk_preference: 0.24,
      patience: 0.75,
      aggressiveness: 0.18,
      uncertainty_tolerance: 0.34
    }
  };

  propose(context: Parameters<AgentPolicy["propose"]>[0]) {
    return createProposal(
      context,
      "WAIT",
      0.5,
      0.45,
      0,
      "ChiefArbiter waits for council proposals before producing final arbitration.",
      ["arbiter_does_not_analyze_raw_market_directly"],
      ["requires_council_vote", "requires_risk_veto_check"]
    );
  }
}
