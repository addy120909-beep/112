import { LearningUpdatePayload, MindState, PerceptionPayload, StateTransition, transitionMindState } from "@mission-control/core";

export class MindStateService {
  private activeState: MindState = "OBSERVING";

  transition(perception: PerceptionPayload, memoryInfluence?: LearningUpdatePayload["memoryInfluence"]): StateTransition {
    const stabilityDelta = memoryInfluence?.mindStabilityDelta ?? 0;
    const riskScore = perception.riskSignals.length * 24 + (1 - perception.signalQuality) * 30 - stabilityDelta * 100;
    const transition = transitionMindState({
      currentState: this.activeState,
      perception,
      riskScore,
      learningSignal: perception.regimeType === "liquidity_thin" || perception.regimeType === "breakout_preparation",
      executionRequested: false
    });
    const influencedTransition = {
      ...transition,
      stabilityScore: clamp(transition.stabilityScore + stabilityDelta)
    };
    this.activeState = influencedTransition.activeState;
    return influencedTransition;
  }
}

function clamp(value: number): number {
  return Math.max(0, Math.min(1, Number(value.toFixed(4))));
}
