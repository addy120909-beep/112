import { MindState, PerceptionPayload } from "./events";

export const SAFE_FALLBACK_STATE: MindState = "OBSERVING";

export interface StateMachineContext {
  currentState: MindState;
  perception?: PerceptionPayload;
  hasSystemError?: boolean;
  riskScore?: number;
  executionRequested?: boolean;
  learningSignal?: boolean;
  now?: string;
}

export interface StateTransition {
  previousState: MindState;
  activeState: MindState;
  trigger: string;
  stabilityScore: number;
  confidence: number;
  safeMode: boolean;
  reason: string;
}

const VALID_STATES: MindState[] = ["OBSERVING", "WAITING", "LEARNING", "CONFUSED", "EXECUTING", "RECOVERY", "RISK_OFF"];

const ALLOWED_TRANSITIONS: Record<MindState, MindState[]> = {
  OBSERVING: ["OBSERVING", "WAITING", "LEARNING", "CONFUSED", "EXECUTING", "RECOVERY", "RISK_OFF"],
  WAITING: ["WAITING", "OBSERVING", "LEARNING", "CONFUSED", "RECOVERY", "RISK_OFF"],
  LEARNING: ["LEARNING", "OBSERVING", "WAITING", "CONFUSED", "RECOVERY", "RISK_OFF"],
  CONFUSED: ["CONFUSED", "OBSERVING", "WAITING", "RECOVERY", "RISK_OFF"],
  EXECUTING: ["EXECUTING", "OBSERVING", "LEARNING", "RECOVERY", "RISK_OFF"],
  RECOVERY: ["RECOVERY", "OBSERVING", "RISK_OFF"],
  RISK_OFF: ["RISK_OFF", "RECOVERY", "OBSERVING"]
};

export function transitionMindState(context: StateMachineContext): StateTransition {
  try {
    const currentState = normalizeState(context.currentState);
    const perception = context.perception;
    const riskScore = clampRiskScore(context.riskScore ?? 0);

    let target: MindState = SAFE_FALLBACK_STATE;
    let trigger = "safe_fallback";
    let reason = "Fallback to observation while preserving system safety.";
    let confidence = 0.5;
    let safeMode = false;

    if (riskScore >= 85) {
      target = "RISK_OFF";
      trigger = "risk_score_high";
      reason = "Risk score reached protective threshold.";
      confidence = 0.95;
    } else if (context.hasSystemError) {
      target = "RECOVERY";
      trigger = "system_error";
      reason = "Recoverable infrastructure or data error detected.";
      confidence = 0.9;
    } else if (context.executionRequested && riskScore < 60) {
      target = "EXECUTING";
      trigger = "execution_requested";
      reason = "Execution intent is present and risk is below execution guard.";
      confidence = 0.82;
    } else if (!perception || perception.confidence < 0.35) {
      target = "CONFUSED";
      trigger = "low_perception_confidence";
      reason = "Perception confidence is too low for a clean interpretation.";
      confidence = perception?.confidence ?? 0.2;
    } else if (context.learningSignal) {
      target = "LEARNING";
      trigger = "sample_or_memory_signal";
      reason = "A learning sample or memory update is more important than immediate action.";
      confidence = 0.78;
    } else if (perception.signalQuality < 0.45 || perception.riskSignals.length > 0) {
      target = "WAITING";
      trigger = "weak_or_risky_signal";
      reason = "Signal quality is weak or risk signals remain unresolved.";
      confidence = perception.confidence;
    } else {
      target = "OBSERVING";
      trigger = "healthy_observation";
      reason = "Market is interpretable, but no approved execution need exists.";
      confidence = perception.confidence;
    }

    if (!ALLOWED_TRANSITIONS[currentState].includes(target)) {
      safeMode = true;
      target = SAFE_FALLBACK_STATE;
      trigger = "invalid_transition_blocked";
      reason = `Blocked invalid transition from ${currentState}.`;
      confidence = 0.4;
    }

    return {
      previousState: currentState,
      activeState: target,
      trigger,
      stabilityScore: stabilityScore(currentState, target, riskScore, perception?.confidence ?? 0),
      confidence: clamp(confidence),
      safeMode,
      reason
    };
  } catch (error) {
    return {
      previousState: SAFE_FALLBACK_STATE,
      activeState: SAFE_FALLBACK_STATE,
      trigger: "state_machine_exception",
      stabilityScore: 0.1,
      confidence: 0,
      safeMode: true,
      reason: error instanceof Error ? error.message : "Unknown state machine error."
    };
  }
}

export function validateTransition(from: MindState, to: MindState): boolean {
  return ALLOWED_TRANSITIONS[normalizeState(from)].includes(normalizeState(to));
}

export function normalizeState(state: MindState | string | undefined): MindState {
  return VALID_STATES.includes(state as MindState) ? (state as MindState) : SAFE_FALLBACK_STATE;
}

function stabilityScore(from: MindState, to: MindState, riskScore: number, confidence: number): number {
  const continuity = from === to ? 0.25 : 0;
  const riskPenalty = riskScore >= 60 ? 0.2 : 0;
  const confidenceScore = clamp(confidence);
  return clamp(0.55 + continuity + confidenceScore * 0.25 - riskPenalty);
}

function clamp(value: number): number {
  return Math.max(0, Math.min(1, value));
}

function clampRiskScore(value: number): number {
  return Math.max(0, Math.min(100, value));
}
