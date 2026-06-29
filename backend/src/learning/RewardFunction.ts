import { RewardPayload } from "@mission-control/core";
import { Trajectory } from "./ExperienceCollector";

export class RewardFunction {
  compute(trajectory: Trajectory): RewardPayload {
    const profitScore = normalizeSigned(trajectory.outcome.profitOutcome);
    const riskPenalty = clamp(trajectory.outcome.riskExposure * 0.35 + trajectory.perception.riskSignals.length * 0.08);
    const correctnessScore = clamp(1 - trajectory.counterfactual.regretScore);
    const stabilityScore = clamp(trajectory.mind.stabilityScore);
    const missedOpportunityPenalty = clamp(trajectory.outcome.missedOpportunity * 0.25);
    const rewardScore = clamp(profitScore * 0.35 + correctnessScore * 0.25 + stabilityScore * 0.25 + trajectory.outcome.outcomeQuality * 0.15);
    const finalScore = clamp(rewardScore - riskPenalty - missedOpportunityPenalty);

    return {
      trajectoryId: trajectory.id,
      rewardScore: round(rewardScore),
      riskPenalty: round(riskPenalty),
      stabilityScore: round(stabilityScore),
      correctnessScore: round(correctnessScore),
      missedOpportunityPenalty: round(missedOpportunityPenalty),
      finalScore: round(finalScore),
      explanation: `reward=${round(rewardScore)} riskPenalty=${round(riskPenalty)} stability=${round(stabilityScore)} regret=${trajectory.counterfactual.regretScore}`
    };
  }
}

function normalizeSigned(value: number): number {
  return clamp((value + 1) / 2);
}

function clamp(value: number): number {
  return Math.max(0, Math.min(1, value));
}

function round(value: number): number {
  return Number(value.toFixed(4));
}
