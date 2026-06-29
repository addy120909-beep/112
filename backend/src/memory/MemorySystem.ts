import { DecisionPayload, LearningUpdatePayload, MemoryWritePayload, MindStatePayload, PerceptionPayload } from "@mission-control/core";
import { MemoryStore } from "./MemoryStore";

export class MemorySystem {
  constructor(private readonly store: MemoryStore) {}

  async remember(perception: PerceptionPayload, mind: MindStatePayload, decision: DecisionPayload, linkedEventIds: string[]): Promise<MemoryWritePayload> {
    const memory: MemoryWritePayload = {
      memoryType: decision.action === "RECORD_SAMPLE" ? "pattern" : "episodic",
      key: `${perception.symbol}:${mind.activeState}:${decision.action}`,
      summary: `${mind.activeState} -> ${decision.action}: ${decision.reasoning}`,
      linkedEventIds,
      importance: this.importance(perception, mind)
    };
    await this.store.write(memory);
    return memory;
  }

  async rememberLearning(update: LearningUpdatePayload, linkedEventIds: string[]): Promise<MemoryWritePayload[]> {
    const memories: MemoryWritePayload[] = [
      {
        memoryType: "learning",
        key: `learning:${update.trajectoryId}:${update.suggestedVersion}`,
        summary: `Learning update ${update.suggestedVersion}: final score ${update.reward.finalScore}. ${update.reward.explanation}`,
        linkedEventIds,
        importance: this.learningImportance(update)
      }
    ];
    if (update.failedDecision) {
      memories.push({
        memoryType: "failed_decision",
        key: `failed:${update.trajectoryId}:${update.failedDecision.action}`,
        summary: `Failed decision ${update.failedDecision.action}: regret ${update.failedDecision.regretScore}.`,
        linkedEventIds,
        importance: Math.max(0.5, Math.min(1, update.failedDecision.regretScore))
      });
      memories.push({
        memoryType: "corrected_pattern",
        key: `corrected:${update.trajectoryId}:${update.suggestedVersion}`,
        summary: update.failedDecision.correctedBehavior,
        linkedEventIds,
        importance: 0.72
      });
    }
    for (const memory of memories) {
      await this.store.write(memory);
    }
    return memories;
  }

  private importance(perception: PerceptionPayload, mind: MindStatePayload): number {
    const riskWeight = perception.riskSignals.length * 0.18;
    const stateWeight = mind.activeState === "RISK_OFF" || mind.activeState === "RECOVERY" ? 0.5 : 0.2;
    return Math.max(0, Math.min(1, Number((stateWeight + riskWeight + (1 - perception.confidence) * 0.3).toFixed(4))));
  }

  private learningImportance(update: LearningUpdatePayload): number {
    const lowScoreWeight = 1 - update.reward.finalScore;
    const driftWeight = Object.keys(update.parameterDrift).length * 0.08;
    return Math.max(0, Math.min(1, Number((0.35 + lowScoreWeight * 0.35 + driftWeight).toFixed(4))));
  }
}
