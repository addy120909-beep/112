import type { AgentLearningUpdatePayload, PerceptionPayload } from "@mission-control/core";
import type { AgentPerformanceSnapshot } from "../schemas/AgentDecisionSchemas";
import { clamp01 } from "../schemas/AgentDecisionSchemas";

export interface AgentPerformancePersistence {
  get(agentId: string): AgentPerformanceSnapshot | undefined;
  set(agentId: string, value: AgentPerformanceSnapshot): void;
}

export class InMemoryAgentPerformancePersistence implements AgentPerformancePersistence {
  private readonly records = new Map<string, AgentPerformanceSnapshot>();

  get(agentId: string): AgentPerformanceSnapshot | undefined {
    const record = this.records.get(agentId);
    return record ? { ...record } : undefined;
  }

  set(agentId: string, value: AgentPerformanceSnapshot): void {
    this.records.set(agentId, { ...value });
  }
}

export class AgentPerformanceStore {
  constructor(private readonly persistence: AgentPerformancePersistence = new InMemoryAgentPerformancePersistence()) {}

  snapshot(agentId: string): AgentPerformanceSnapshot {
    return (
      this.persistence.get(agentId) ?? {
        voteWeight: 0.5,
        regretScore: 0.25,
        performanceScore: 0.5,
        regimeFitScore: 0.5
      }
    );
  }

  update(agentId: string, rewardScore: number, regretScore: number, riskAdjustedScore: number, regimeFitScore: number): AgentLearningUpdatePayload {
    const previous = this.snapshot(agentId);
    const updatedVoteWeight = clamp01(previous.voteWeight * 0.82 + riskAdjustedScore * 0.18);
    const next: AgentPerformanceSnapshot = {
      voteWeight: updatedVoteWeight,
      regretScore: clamp01(previous.regretScore * 0.8 + regretScore * 0.2),
      performanceScore: clamp01(previous.performanceScore * 0.8 + rewardScore * 0.2),
      regimeFitScore: clamp01(previous.regimeFitScore * 0.8 + regimeFitScore * 0.2)
    };
    this.persistence.set(agentId, next);
    return {
      agent_id: agentId,
      reward_score: clamp01(rewardScore),
      regret_score: clamp01(regretScore),
      proposal_accuracy: clamp01(1 - regretScore),
      risk_adjusted_score: clamp01(riskAdjustedScore),
      regime_fit_score: clamp01(regimeFitScore),
      updated_vote_weight: updatedVoteWeight
    };
  }

  regimeFit(agentId: string, perception: PerceptionPayload): number {
    if (agentId === "momentum_scout") {
      return perception.regimeType === "breakout_preparation" || perception.regimeType === "trend_favorable" ? 0.82 : 0.42;
    }
    if (agentId === "arbitrage_specialist") {
      return perception.regimeType === "mean_reversion_favorable" || perception.regimeType === "transition_zone" ? 0.8 : 0.38;
    }
    if (agentId === "contrarian_analyst") {
      return perception.regimeType === "noise_dominated" || perception.regimeType === "breakout_preparation" ? 0.68 : 0.46;
    }
    if (agentId === "risk_sentinel" || agentId === "conservative_guardian") {
      return perception.riskSignals.length > 0 ? 0.78 : 0.56;
    }
    return 0.5;
  }
}
