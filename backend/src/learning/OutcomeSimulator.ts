import { DecisionPayload, MarketTickPayload, MindStatePayload, OutcomePayload, PerceptionPayload } from "@mission-control/core";

export class OutcomeSimulator {
  evaluate(market: MarketTickPayload, perception: PerceptionPayload, mind: MindStatePayload, decision: DecisionPayload): OutcomePayload {
    const directionBias = perception.trendDirection === "up" ? 1 : perception.trendDirection === "down" ? -1 : 0;
    const volatilityDrag = market.volatility * 18;
    const liquidityDrag = perception.riskSignals.includes("liquidity_thin") ? 0.18 : 0;
    const confidenceEdge = decision.confidence * 0.55 + perception.signalQuality * 0.35;
    const actionMultiplier = actionScore(decision.action);
    const simulatedReturn = clampSigned((confidenceEdge + directionBias * 0.04 - volatilityDrag - liquidityDrag) * actionMultiplier);
    const riskExposure = clamp(perception.riskSignals.length * 0.22 + market.volatility * 12 + market.spreadBps / 30);
    const missedOpportunity = clamp(
      decision.action === "WAIT" || decision.action === "OBSERVE" || decision.action === "RECORD_SAMPLE"
        ? Math.max(0, perception.signalQuality - riskExposure * 0.35)
        : 0.05
    );
    return {
      decisionAction: decision.action,
      symbol: market.symbol,
      simulated: true,
      profitOutcome: round(simulatedReturn),
      riskExposure: round(riskExposure),
      missedOpportunity: round(missedOpportunity),
      observationWindowMs: 60_000,
      outcomeQuality: round(clamp(mind.confidence * 0.35 + perception.confidence * 0.35 + (1 - riskExposure) * 0.3)),
      reason: "Deterministic V4.1 shadow outcome from confidence, signal quality, liquidity, volatility, and mind stability."
    };
  }
}

function actionScore(action: DecisionPayload["action"]): number {
  if (action === "EXPLAIN_RISK" || action === "RISK_OFF" || action === "RECOVER") {
    return 0.15;
  }
  if (action === "RECORD_SAMPLE") {
    return 0.35;
  }
  if (action === "WAIT" || action === "OBSERVE") {
    return 0.25;
  }
  return 0.5;
}

function clamp(value: number): number {
  return Math.max(0, Math.min(1, value));
}

function clampSigned(value: number): number {
  return Math.max(-1, Math.min(1, value));
}

function round(value: number): number {
  return Number(value.toFixed(4));
}
