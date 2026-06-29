import type { ArbiterDecisionPayload, ExecutionCandidatePayload } from "@mission-control/core";

export class ExecutionValidationLayer {
  validateShadowCandidate(councilId: string, decision: ArbiterDecisionPayload): ExecutionCandidatePayload | undefined {
    if (!decision.execution_candidate) {
      return undefined;
    }
    if (decision.risk_vetoed) {
      return this.blocked(councilId, decision, "blocked_risk_veto", "Risk veto blocks the execution candidate.");
    }
    if (decision.final_action !== "BUY" && decision.final_action !== "SELL") {
      return this.blocked(councilId, decision, "invalid", "Only BUY or SELL can be represented as shadow execution candidates.");
    }
    return this.blocked(
      councilId,
      decision,
      "blocked_shadow_mode",
      "Shadow execution candidate only. Safe Promotion Gate, execution validation, and human approval still block live use."
    );
  }

  private blocked(
    councilId: string,
    decision: ArbiterDecisionPayload,
    validationStatus: ExecutionCandidatePayload["validation_status"],
    reason: string
  ): ExecutionCandidatePayload {
    return {
      candidate_id: `${councilId}:execution_candidate:${decision.timestamp}`,
      decision_id: decision.decision_id,
      timestamp: decision.timestamp,
      symbol: decision.symbol,
      action: decision.final_action,
      shadow_mode: true,
      approved_for_live: false,
      validation_status: validationStatus,
      required_gates: ["RiskSentinel", "SafePromotionGate", "ExecutionValidationLayer", "HumanApproval"],
      reason
    };
  }
}
