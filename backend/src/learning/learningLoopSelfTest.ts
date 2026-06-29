import assert from "node:assert/strict";
import type { CounterfactualPayload, DecisionPayload, MarketTickPayload, MindStatePayload, PerceptionPayload } from "@mission-control/core";
import { LearningLoopEngine } from "./LearningLoopEngine";

const market: MarketTickPayload = {
  symbol: "BTC-USDT-SWAP",
  price: 60385.4,
  markPrice: 60384.6,
  volume: 1520,
  volumeRatio: 1.12,
  spreadBps: 4.2,
  volatility: 0.011,
  timestamp: "2026-06-28T18:05:06.000Z"
};

const perception: PerceptionPayload = {
  symbol: market.symbol,
  regimeType: "transition_zone",
  trendDirection: "flat",
  signalQuality: 0.54,
  confidence: 0.61,
  riskSignals: [],
  observations: ["self-test perception"]
};

const mind: MindStatePayload = {
  previousState: "OBSERVING",
  activeState: "LEARNING",
  trigger: "sample_or_memory_signal",
  stabilityScore: 0.72,
  confidence: 0.78,
  safeMode: false,
  reason: "Self-test learning state."
};

const decision: DecisionPayload = {
  action: "RECORD_SAMPLE",
  confidence: 0.61,
  reasoning: "Self-test sample decision.",
  timestamp: market.timestamp,
  executionAllowed: false,
  evidence: ["regime:transition_zone"]
};

const counterfactual: CounterfactualPayload = {
  baseDecisionAction: decision.action,
  ifTrade: {
    expectedOutcome: "Trade requires execution authority.",
    riskDelta: 34
  },
  ifWait: {
    expectedOutcome: "Waiting preserves observation quality.",
    riskDelta: 17
  },
  regretScore: 0.17,
  conclusion: "Recording sample is favored."
};

const engine = new LearningLoopEngine();
const result = engine.run(market, perception, mind, decision, counterfactual);
const influence = engine.currentMemoryInfluence();

assert.equal(result.learningUpdate.shadowMode, true);
assert.equal(result.strategyVersion.status, "shadow");
assert.equal(result.strategyVersion.executionApproved, false);
assert.equal(result.promotionGate.approved, false);
assert.equal(result.promotionGate.validationMode, "shadow");
assert.equal(decision.executionAllowed, false);
assert.equal(typeof influence.perceptionWeightDelta, "number");
assert.equal(typeof influence.decisionConfidenceDelta, "number");
assert.equal(typeof influence.mindStabilityDelta, "number");

console.log("Learning loop self-test passed: shadow-only evolution, promotion gate blocked, memory influence available.");
