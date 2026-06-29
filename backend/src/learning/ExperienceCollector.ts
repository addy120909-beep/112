import {
  CounterfactualPayload,
  DecisionPayload,
  MarketTickPayload,
  MindStatePayload,
  OutcomePayload,
  PerceptionPayload
} from "@mission-control/core";

export interface Trajectory {
  id: string;
  createdAt: string;
  market: MarketTickPayload;
  perception: PerceptionPayload;
  mind: MindStatePayload;
  decision: DecisionPayload;
  outcome: OutcomePayload;
  counterfactual: CounterfactualPayload;
}

export class ExperienceCollector {
  private sequence = 0;
  private readonly trajectories: Trajectory[] = [];

  constructor(private readonly maxTrajectories = 1000) {}

  collect(
    market: MarketTickPayload,
    perception: PerceptionPayload,
    mind: MindStatePayload,
    decision: DecisionPayload,
    outcome: OutcomePayload,
    counterfactual: CounterfactualPayload
  ): Trajectory {
    this.sequence += 1;
    const trajectory: Trajectory = {
      id: `traj_${this.sequence.toString().padStart(8, "0")}`,
      createdAt: new Date().toISOString(),
      market,
      perception,
      mind,
      decision,
      outcome,
      counterfactual
    };
    this.trajectories.push(trajectory);
    if (this.trajectories.length > this.maxTrajectories) {
      this.trajectories.shift();
    }
    return trajectory;
  }

  recent(limit = 50): Trajectory[] {
    return this.trajectories.slice(Math.max(0, this.trajectories.length - limit));
  }
}
