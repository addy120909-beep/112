import type { AgentPolicy } from "../schemas/AgentDecisionSchemas";
import { AGENT_THRESHOLDS, createCritique, createProposal } from "../schemas/AgentDecisionSchemas";

export class RiskSentinel implements AgentPolicy {
  readonly profile = {
    agent_id: "risk_sentinel" as const,
    agent_name: "RiskSentinel",
    role: "Evaluates exposure, drawdown proxy, volatility, liquidity, and abnormality with veto power.",
    mind_bias: {
      risk_preference: 0.05,
      patience: 0.96,
      aggressiveness: 0.02,
      uncertainty_tolerance: 0.12
    }
  };

  propose(context: Parameters<AgentPolicy["propose"]>[0]) {
    const thin = context.market.volumeRatio < AGENT_THRESHOLDS.thinVolumeRatio || context.market.spreadBps > AGENT_THRESHOLDS.wideSpreadBps;
    const volatile = context.market.volatility > AGENT_THRESHOLDS.highVolatility;
    const unstable = context.mind.stabilityScore < 0.45;
    const riskScore = Math.min(1, (thin ? 0.32 : 0) + (volatile ? 0.28 : 0) + (unstable ? 0.28 : 0) + context.perception.riskSignals.length * 0.16);
    return createProposal(
      context,
      riskScore > AGENT_THRESHOLDS.riskVetoRiskScore ? "REDUCE_RISK" : "WAIT",
      riskScore > AGENT_THRESHOLDS.riskVetoRiskScore ? 0.92 : 0.68,
      riskScore,
      0,
      riskScore > AGENT_THRESHOLDS.riskVetoRiskScore
        ? "RiskSentinel sees veto-level risk and blocks execution candidates."
        : "RiskSentinel does not see veto-level risk, but still keeps the council shadow-only.",
      [`thin:${thin}`, `volatile:${volatile}`, `mind_stability:${context.mind.stabilityScore}`, `risk_signals:${context.perception.riskSignals.join("|")}`],
      ["risk_gate_required", "safe_promotion_gate_required"]
    );
  }

  critique(context: Parameters<NonNullable<AgentPolicy["critique"]>>[0], proposals: Parameters<NonNullable<AgentPolicy["critique"]>>[1]) {
    return proposals
      .filter((proposal) => proposal.agent_id !== this.profile.agent_id)
      .map((proposal) =>
        createCritique(
          context,
          proposal,
          Math.max(0, 1 - proposal.proposal.risk_score),
          proposal.proposal.risk_score,
          proposal.proposal.risk_score > 0.6
            ? "Risk score is too high for an execution candidate."
            : "Risk is observable but remains subject to sentinel veto.",
          proposal.proposal.risk_score > 0.6 ? ["agent_risk_score_high"] : [],
          "Keep all outputs in shadow mode and require veto clearance."
        )
      );
  }
}
