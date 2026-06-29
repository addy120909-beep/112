import {
  LearningUpdatePayload,
  PromotionGatePayload,
  RewardPayload,
  StrategyParameters,
  StrategyVersionPayload
} from "@mission-control/core";
import { Trajectory } from "./ExperienceCollector";
import { RewardFunction } from "./RewardFunction";

export class StrategyEvolutionEngine {
  private readonly rewardFunction = new RewardFunction();
  private readonly versions: StrategyVersionPayload[] = [baseVersion()];

  evaluateTrajectory(trajectory: Trajectory): LearningUpdatePayload {
    const reward = this.computeReward(trajectory);
    const previous = this.currentVersion();
    const parameterDrift = this.updateParameters(trajectory, reward, previous.parameters);
    const next = this.generateNewStrategyVersion(previous, parameterDrift, reward, trajectory);
    const failedDecision = trajectory.counterfactual.regretScore > 0.28 || reward.finalScore < 0.38
      ? {
          action: trajectory.decision.action,
          regretScore: trajectory.counterfactual.regretScore,
          correctedBehavior: this.correctedBehavior(trajectory, reward)
        }
      : undefined;

    return {
      trajectoryId: trajectory.id,
      shadowMode: true,
      reward,
      currentVersion: previous.version,
      suggestedVersion: next.version,
      parameterDrift,
      learningEvents: this.learningEvents(trajectory, reward, parameterDrift),
      failedDecision,
      memoryInfluence: {
        perceptionWeightDelta: round((reward.finalScore - 0.5) * 0.06),
        decisionConfidenceDelta: round((reward.correctnessScore - 0.5) * 0.05),
        mindStabilityDelta: round((reward.stabilityScore - 0.5) * 0.04)
      }
    };
  }

  computeReward(trajectory: Trajectory): RewardPayload {
    return this.rewardFunction.compute(trajectory);
  }

  updateParameters(trajectory: Trajectory, reward: RewardPayload, current: StrategyParameters): Partial<StrategyParameters> {
    const poorReward = reward.finalScore < 0.42;
    const highRegret = trajectory.counterfactual.regretScore > 0.22;
    const highRisk = reward.riskPenalty > 0.35;
    const drift: Partial<StrategyParameters> = {
      entryThreshold: clamp(round(current.entryThreshold + (poorReward ? 0.015 : -0.005))),
      exitThreshold: clamp(round(current.exitThreshold + (highRegret ? -0.01 : 0.004))),
      riskSensitivity: clamp(round(current.riskSensitivity + (highRisk ? 0.02 : -0.004))),
      volatilityFilter: clamp(round(current.volatilityFilter + (trajectory.market.volatility > 0.018 ? 0.015 : -0.003))),
      confidenceFloor: clamp(round(current.confidenceFloor + (trajectory.decision.confidence < 0.55 ? 0.012 : -0.004))),
      regimeBias: {
        ...current.regimeBias,
        [trajectory.perception.regimeType]: clamp(round(current.regimeBias[trajectory.perception.regimeType] + (poorReward ? -0.02 : 0.012)))
      }
    };
    return drift;
  }

  generateNewStrategyVersion(
    previous: StrategyVersionPayload,
    drift: Partial<StrategyParameters>,
    reward: RewardPayload,
    trajectory: Trajectory
  ): StrategyVersionPayload {
    const nextPatch = Number(previous.version.split(".").at(-1) ?? "0") + 1;
    const version = `v4.1.${nextPatch}`;
    const parameters = mergeParameters(previous.parameters, drift);
    const next: StrategyVersionPayload = {
      version,
      parentVersion: previous.version,
      status: "shadow",
      parameters,
      changedParameters: drift,
      reason: `Shadow drift from trajectory ${trajectory.id}: ${reward.explanation}`,
      performanceDelta: round(reward.finalScore - 0.5),
      createdAt: new Date().toISOString(),
      executionApproved: false
    };
    this.versions.push(next);
    if (this.versions.length > 120) {
      this.versions.splice(1, 1);
    }
    return next;
  }

  evaluatePromotionGate(version: StrategyVersionPayload, recentRewards: RewardPayload[]): PromotionGatePayload {
    const last = recentRewards.slice(-5);
    const averageFinal = average(last.map((reward) => reward.finalScore));
    const averageRegretProxy = average(last.map((reward) => 1 - reward.correctnessScore));
    const averageStability = average(last.map((reward) => reward.stabilityScore));
    const consistentRewardImprovement = last.length >= 3 && averageFinal > 0.58;
    const reducedRegretScore = last.length >= 3 && averageRegretProxy < 0.22;
    const stableMindStateTransitions = last.length >= 3 && averageStability > 0.62;
    const approved = false;
    return {
      version: version.version,
      approved,
      validationMode: "shadow",
      consistentRewardImprovement,
      reducedRegretScore,
      stableMindStateTransitions,
      reason: approved
        ? "Shadow validation passed, but execution is still blocked by Constitution."
        : "Shadow candidate only. Human approval and a future ADR are required before execution integration."
    };
  }

  currentVersion(): StrategyVersionPayload {
    return this.versions[this.versions.length - 1];
  }

  recentVersions(limit = 20): StrategyVersionPayload[] {
    return this.versions.slice(-limit);
  }

  private correctedBehavior(trajectory: Trajectory, reward: RewardPayload): string {
    if (reward.riskPenalty > 0.35) {
      return "Increase risk sensitivity and require cleaner liquidity before raising confidence.";
    }
    if (trajectory.counterfactual.regretScore > 0.28) {
      return "Favor sample collection over simulated execution intent until regret falls.";
    }
    return "Keep observing but reduce confidence when mind stability is weak.";
  }

  private learningEvents(trajectory: Trajectory, reward: RewardPayload, drift: Partial<StrategyParameters>): string[] {
    const events = [`trajectory:${trajectory.id}`, `final_score:${reward.finalScore}`, `regime:${trajectory.perception.regimeType}`];
    if (reward.finalScore < 0.42) {
      events.push("failed_decision_tracked");
    }
    if (drift.riskSensitivity !== undefined) {
      events.push(`risk_sensitivity:${drift.riskSensitivity}`);
    }
    return events;
  }
}

function baseVersion(): StrategyVersionPayload {
  return {
    version: "v4.1.0",
    parentVersion: null,
    status: "shadow",
    parameters: {
      entryThreshold: 0.62,
      exitThreshold: 0.42,
      riskSensitivity: 0.55,
      volatilityFilter: 0.5,
      confidenceFloor: 0.5,
      regimeBias: {
        mean_reversion_favorable: 0.58,
        trend_favorable: 0.54,
        liquidity_thin: 0.22,
        transition_zone: 0.36,
        noise_dominated: 0.18,
        breakout_preparation: 0.44,
        unknown: 0.2
      }
    },
    changedParameters: {},
    reason: "Base V4.1 shadow learning strategy.",
    performanceDelta: 0,
    createdAt: new Date().toISOString(),
    executionApproved: false
  };
}

function mergeParameters(current: StrategyParameters, drift: Partial<StrategyParameters>): StrategyParameters {
  return {
    ...current,
    ...drift,
    regimeBias: {
      ...current.regimeBias,
      ...(drift.regimeBias ?? {})
    }
  };
}

function average(values: number[]): number {
  if (values.length === 0) {
    return 0;
  }
  return values.reduce((sum, value) => sum + value, 0) / values.length;
}

function clamp(value: number): number {
  return Math.max(0, Math.min(1, value));
}

function round(value: number): number {
  return Number(value.toFixed(4));
}
