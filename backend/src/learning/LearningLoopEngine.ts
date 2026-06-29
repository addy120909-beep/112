import {
  CounterfactualPayload,
  DecisionPayload,
  LearningUpdatePayload,
  MarketTickPayload,
  MindStatePayload,
  OutcomePayload,
  PerceptionPayload,
  PromotionGatePayload,
  StrategyVersionPayload
} from "@mission-control/core";
import { ExperienceCollector, Trajectory } from "./ExperienceCollector";
import { OutcomeSimulator } from "./OutcomeSimulator";
import { StrategyEvolutionEngine } from "./StrategyEvolutionEngine";

export interface LearningLoopResult {
  trajectory: Trajectory;
  outcome: OutcomePayload;
  learningUpdate: LearningUpdatePayload;
  strategyVersion: StrategyVersionPayload;
  promotionGate: PromotionGatePayload;
}

export class LearningLoopEngine {
  private readonly outcomes = new OutcomeSimulator();
  private readonly collector = new ExperienceCollector();
  private readonly evolution = new StrategyEvolutionEngine();
  private readonly recentRewards: LearningUpdatePayload["reward"][] = [];
  private memoryInfluence: LearningUpdatePayload["memoryInfluence"] = {
    perceptionWeightDelta: 0,
    decisionConfidenceDelta: 0,
    mindStabilityDelta: 0
  };

  currentMemoryInfluence(): LearningUpdatePayload["memoryInfluence"] {
    return { ...this.memoryInfluence };
  }

  run(
    market: MarketTickPayload,
    perception: PerceptionPayload,
    mind: MindStatePayload,
    decision: DecisionPayload,
    counterfactual: CounterfactualPayload
  ): LearningLoopResult {
    const outcome = this.evaluateOutcome(market, perception, mind, decision);
    return this.runWithOutcome(market, perception, mind, decision, outcome, counterfactual);
  }

  evaluateOutcome(
    market: MarketTickPayload,
    perception: PerceptionPayload,
    mind: MindStatePayload,
    decision: DecisionPayload
  ): OutcomePayload {
    return this.outcomes.evaluate(market, perception, mind, decision);
  }

  runWithOutcome(
    market: MarketTickPayload,
    perception: PerceptionPayload,
    mind: MindStatePayload,
    decision: DecisionPayload,
    outcome: OutcomePayload,
    counterfactual: CounterfactualPayload
  ): LearningLoopResult {
    const trajectory = this.collector.collect(market, perception, mind, decision, outcome, counterfactual);
    const learningUpdate = this.evolution.evaluateTrajectory(trajectory);
    this.applyMemoryInfluence(learningUpdate.memoryInfluence);
    this.recentRewards.push(learningUpdate.reward);
    if (this.recentRewards.length > 50) {
      this.recentRewards.shift();
    }
    const strategyVersion = this.evolution.currentVersion();
    const promotionGate = this.evolution.evaluatePromotionGate(strategyVersion, this.recentRewards);
    return {
      trajectory,
      outcome,
      learningUpdate,
      strategyVersion,
      promotionGate
    };
  }

  private applyMemoryInfluence(next: LearningUpdatePayload["memoryInfluence"]): void {
    this.memoryInfluence = {
      perceptionWeightDelta: clamp(round(this.memoryInfluence.perceptionWeightDelta * 0.82 + next.perceptionWeightDelta)),
      decisionConfidenceDelta: clamp(round(this.memoryInfluence.decisionConfidenceDelta * 0.82 + next.decisionConfidenceDelta)),
      mindStabilityDelta: clamp(round(this.memoryInfluence.mindStabilityDelta * 0.82 + next.mindStabilityDelta))
    };
  }
}

function clamp(value: number): number {
  return Math.max(-0.08, Math.min(0.08, value));
}

function round(value: number): number {
  return Number(value.toFixed(4));
}
