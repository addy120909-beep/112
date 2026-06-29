import { CounterfactualPayload, DecisionPayload, PerceptionPayload } from "@mission-control/core";

export class CounterfactualEngine {
  evaluate(perception: PerceptionPayload, decision: DecisionPayload): CounterfactualPayload {
    const riskMagnitude = perception.riskSignals.length * 12 + (1 - perception.signalQuality) * 20;
    const waitBenefit = decision.action === "WAIT" || decision.action === "RECORD_SAMPLE" ? 8 : 2;
    const tradeRisk = Math.min(100, riskMagnitude + 18);
    const waitRisk = Math.max(0, riskMagnitude - waitBenefit);
    const regretScore = Math.max(0, Math.min(1, Number(((tradeRisk - waitRisk) / 100).toFixed(4))));
    return {
      baseDecisionAction: decision.action,
      ifTrade: {
        expectedOutcome: tradeRisk > 35 ? "Higher chance of noisy or costly execution." : "Trade may work, but still requires execution authority.",
        riskDelta: Number(tradeRisk.toFixed(2))
      },
      ifWait: {
        expectedOutcome: waitRisk < tradeRisk ? "More data can be collected while avoiding weak execution." : "Waiting may miss momentum.",
        riskDelta: Number(waitRisk.toFixed(2))
      },
      regretScore,
      conclusion: regretScore >= 0.2 ? "Waiting or recording sample is favored." : "No strong regret difference detected."
    };
  }
}
