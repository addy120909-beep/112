import { DecisionPayload, MindStatePayload, PerceptionPayload } from "@mission-control/core";

export class NarrativeEngine {
  narrate(perception: PerceptionPayload, mind: MindStatePayload, decision: DecisionPayload): DecisionPayload {
    const riskText =
      perception.riskSignals.length > 0
        ? `Risk signals: ${perception.riskSignals.join(", ")}.`
        : "No major risk noise is visible.";
    const narrative = [
      `I am in ${mind.activeState}.`,
      `The market is perceived as ${perception.regimeType}, trend ${perception.trendDirection}.`,
      riskText,
      `My action is ${decision.action} with ${Math.round(decision.confidence * 100)}% confidence.`,
      decision.reasoning
    ].join(" ");
    return {
      ...decision,
      narrative
    };
  }
}
