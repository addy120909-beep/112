import {
  DecisionPayload,
  MarketTickPayload,
  MissionEvent,
  createEvent
} from "@mission-control/core";
import { CounterfactualEngine } from "../counterfactual/CounterfactualEngine";
import { DecisionEngine } from "../decision/DecisionEngine";
import { withEngineBoundary } from "../errors";
import { EventPublisher } from "../events/EventPublisher";
import { CouncilExecutionBridge } from "../execution/CouncilExecutionBridge";
import { LearningLoopEngine } from "../learning/LearningLoopEngine";
import { MarketFeed } from "../market/MarketFeed";
import { MemorySystem } from "../memory/MemorySystem";
import { MindStateService } from "../mind/MindStateService";
import { NarrativeEngine } from "../narrative/NarrativeEngine";
import { PerceptionEngine } from "../perception/PerceptionEngine";
import { CouncilEngine } from "../agents/council/CouncilEngine";

export class DocumentaryEngine {
  constructor(
    private readonly feed: MarketFeed,
    private readonly publisher: EventPublisher,
    private readonly perceptionEngine: PerceptionEngine,
    private readonly mindStateService: MindStateService,
    private readonly decisionEngine: DecisionEngine,
    private readonly narrativeEngine: NarrativeEngine,
    private readonly memorySystem: MemorySystem,
    private readonly counterfactualEngine: CounterfactualEngine,
    private readonly learningLoopEngine: LearningLoopEngine,
    private readonly councilEngine: CouncilEngine = new CouncilEngine(),
    private readonly councilExecutionBridge: CouncilExecutionBridge = new CouncilExecutionBridge()
  ) {}

  start(): void {
    this.feed.start((tick) => {
      void this.processTick(tick);
    });
  }

  stop(): void {
    this.feed.stop();
  }

  private async processTick(tick: MarketTickPayload): Promise<void> {
    const publish = async (event: MissionEvent) => this.publisher.publish(event);
    await withEngineBoundary("pipeline", publish, async () => {
      const marketEvent = createEvent("MARKET_TICK", "market_data", tick) as MissionEvent;
      await publish(marketEvent);
      const memoryInfluence = this.learningLoopEngine.currentMemoryInfluence();

      const perception = await withEngineBoundary("perception_engine", publish, () => this.perceptionEngine.interpret(tick, memoryInfluence));
      if (!perception) {
        return;
      }
      const perceptionEvent = createEvent("PERCEPTION_UPDATE", "perception_engine", perception) as MissionEvent;
      await publish(perceptionEvent);

      const mind = await withEngineBoundary("mind_state_machine", publish, () => this.mindStateService.transition(perception, memoryInfluence));
      if (!mind) {
        return;
      }
      const mindEvent = createEvent("MIND_STATE_UPDATE", "mind_state_machine", mind) as MissionEvent;
      await publish(mindEvent);

      const decisionBase = await withEngineBoundary("decision_engine", publish, () => this.decisionEngine.decide(perception, mind, memoryInfluence));
      if (!decisionBase) {
        return;
      }
      const decision = await withEngineBoundary("narrative_engine", publish, () => this.narrativeEngine.narrate(perception, mind, decisionBase));
      if (!decision) {
        return;
      }
      const decisionEvent = createEvent("DECISION_EVENT", "decision_engine", decision) as MissionEvent;
      await publish(decisionEvent);

      const council = await withEngineBoundary("council_engine", publish, () => this.councilEngine.evaluate(tick, perception, mind));
      if (council) {
        for (const proposal of council.proposals) {
          await publish(createEvent("AGENT_PROPOSAL", "agent_runtime", proposal) as MissionEvent);
        }
        for (const critique of council.critiques) {
          await publish(createEvent("AGENT_CRITIQUE", "debate_engine", critique) as MissionEvent);
        }
        await publish(createEvent("COUNCIL_CONFLICT_UPDATE", "council_engine", council.conflict) as MissionEvent);
        await publish(createEvent("COUNCIL_VOTE", "voting_engine", council.vote) as MissionEvent);
        await publish(createEvent("RISK_VETO", "risk_sentinel", council.riskVeto) as MissionEvent);
        await publish(createEvent("ARBITER_DECISION", "chief_arbiter", council.arbiterDecision) as MissionEvent);
        const councilCounterfactualDecision: DecisionPayload = {
          action: council.arbiterDecision.final_action === "BUY" || council.arbiterDecision.final_action === "SELL" ? "EXECUTE_SIMULATED" : "WAIT",
          confidence: council.arbiterDecision.confidence,
          reasoning: `Shadow council arbiter ${council.arbiterDecision.final_action}: ${council.arbiterDecision.arbiter_reasoning}`,
          timestamp: new Date(council.arbiterDecision.timestamp).toISOString(),
          executionAllowed: false,
          evidence: [
            `council_consensus:${council.arbiterDecision.council_consensus}`,
            `internal_conflict:${council.arbiterDecision.internal_conflict}`,
            `risk_vetoed:${council.arbiterDecision.risk_vetoed}`
          ]
        };
        const councilCounterfactual = await withEngineBoundary("counterfactual_engine", publish, () =>
          this.counterfactualEngine.evaluate(perception, councilCounterfactualDecision)
        );
        if (councilCounterfactual) {
          await publish(createEvent("COUNTERFACTUAL_EVENT", "counterfactual_engine", {
            ...councilCounterfactual,
            baseDecisionAction: `COUNCIL_${council.arbiterDecision.final_action}`
          }) as MissionEvent);
        }
        if (council.executionCandidate) {
          const candidateEvent = createEvent("EXECUTION_CANDIDATE", "chief_arbiter", council.executionCandidate) as MissionEvent;
          await publish(candidateEvent);
          const bridgeResult = await withEngineBoundary("council_execution_bridge", publish, () =>
            this.councilExecutionBridge.evaluate(council.executionCandidate!)
          );
          if (bridgeResult) {
            await publish(createEvent("EXECUTION_INTENT", "council_execution_bridge", bridgeResult) as MissionEvent);
          }
        }
        for (const memoryWrite of council.agentMemoryWrites) {
          await publish(createEvent("AGENT_MEMORY_WRITE", "agent_memory", memoryWrite) as MissionEvent);
        }
        for (const learningUpdate of council.agentLearningUpdates) {
          await publish(createEvent("AGENT_LEARNING_UPDATE", "agent_learning", learningUpdate) as MissionEvent);
        }
        await publish(createEvent("STRATEGY_VERSION_EVENT", "strategy_evolution_engine", council.strategyVersion) as MissionEvent);
        for (const agentError of council.agentErrors) {
          await publish(createEvent("AGENT_ERROR", "agent_runtime", agentError) as MissionEvent);
        }
      }

      const outcome = await withEngineBoundary("outcome_simulator", publish, () =>
        this.learningLoopEngine.evaluateOutcome(tick, perception, mind, decision)
      );
      if (!outcome) {
        return;
      }
      const outcomeEvent = createEvent("OUTCOME_EVENT", "outcome_simulator", outcome) as MissionEvent;
      await publish(outcomeEvent);

      const counterfactual = await withEngineBoundary("counterfactual_engine", publish, () => this.counterfactualEngine.evaluate(perception, decision));
      if (!counterfactual) {
        return;
      }
      const counterfactualEvent = createEvent("COUNTERFACTUAL_EVENT", "counterfactual_engine", counterfactual) as MissionEvent;
      await publish(counterfactualEvent);

      const learning = await withEngineBoundary("learning_loop_engine", publish, () =>
        this.learningLoopEngine.runWithOutcome(tick, perception, mind, decision, outcome, counterfactual)
      );
      if (!learning) {
        return;
      }
      const learningEvent = createEvent("LEARNING_UPDATE", "learning_loop_engine", learning.learningUpdate) as MissionEvent;
      await publish(learningEvent);
      const versionEvent = createEvent("STRATEGY_VERSION_EVENT", "strategy_evolution_engine", learning.strategyVersion) as MissionEvent;
      await publish(versionEvent);
      const gateEvent = createEvent("PROMOTION_GATE_EVENT", "promotion_gate", learning.promotionGate) as MissionEvent;
      await publish(gateEvent);

      const linkedEventIds = [
        marketEvent.id,
        perceptionEvent.id,
        mindEvent.id,
        decisionEvent.id,
        outcomeEvent.id,
        counterfactualEvent.id,
        learningEvent.id,
        versionEvent.id,
        gateEvent.id
      ];
      const memory = await withEngineBoundary("memory_system", publish, () =>
        this.memorySystem.remember(perception, mind, decision, linkedEventIds)
      );
      if (memory) {
        await publish(createEvent("MEMORY_WRITE", "memory_system", memory) as MissionEvent);
      }

      const learningMemories = await withEngineBoundary("memory_system", publish, () =>
        this.memorySystem.rememberLearning(learning.learningUpdate, linkedEventIds)
      );
      if (learningMemories) {
        for (const learningMemory of learningMemories) {
          await publish(createEvent("MEMORY_WRITE", "memory_system", learningMemory) as MissionEvent);
        }
      }
    });
  }
}
