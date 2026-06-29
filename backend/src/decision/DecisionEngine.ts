import { DecisionPayload, LearningUpdatePayload, MindStatePayload, PerceptionPayload } from "@mission-control/core";

export class DecisionEngine {
  decide(perception: PerceptionPayload, mind: MindStatePayload, memoryInfluence?: LearningUpdatePayload["memoryInfluence"]): DecisionPayload {
    const timestamp = new Date().toISOString();
    const confidenceDelta = memoryInfluence?.decisionConfidenceDelta ?? 0;
    if (mind.activeState === "RISK_OFF") {
      return this.payload("RISK_OFF", 0.95, "Risk protection is active. No action is allowed.", timestamp, false, perception);
    }
    if (mind.activeState === "RECOVERY") {
      return this.payload("RECOVER", 0.9, "System is recovering from an infrastructure or data issue.", timestamp, false, perception);
    }
    if (mind.activeState === "LEARNING") {
      return this.payload("RECORD_SAMPLE", perception.confidence + confidenceDelta, "Market is useful as a learning sample, not an execution signal.", timestamp, false, perception, confidenceDelta);
    }
    if (mind.activeState === "CONFUSED") {
      return this.payload("EXPLAIN_RISK", perception.confidence + confidenceDelta, "Signals conflict or confidence is too low, so the AI explains uncertainty.", timestamp, false, perception, confidenceDelta);
    }
    if (mind.activeState === "WAITING") {
      return this.payload("WAIT", perception.confidence + confidenceDelta, "Expected edge is not strong enough after risk and liquidity checks.", timestamp, false, perception, confidenceDelta);
    }
    return this.payload("OBSERVE", perception.confidence + confidenceDelta, "Market is interpretable; AI continues observation.", timestamp, false, perception, confidenceDelta);
  }

  private payload(
    action: DecisionPayload["action"],
    confidence: number,
    reasoning: string,
    timestamp: string,
    executionAllowed: boolean,
    perception: PerceptionPayload,
    confidenceDelta = 0
  ): DecisionPayload {
    return {
      action,
      confidence: Math.max(0, Math.min(1, Number(confidence.toFixed(4)))),
      reasoning,
      timestamp,
      executionAllowed,
      evidence: [
        `regime:${perception.regimeType}`,
        `trend:${perception.trendDirection}`,
        `signalQuality:${perception.signalQuality}`,
        `shadowMemoryConfidenceDelta:${confidenceDelta.toFixed(4)}`,
        ...perception.riskSignals
      ]
    };
  }
}
