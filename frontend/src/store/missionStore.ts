import { create } from "zustand";
import type {
  CounterfactualPayload,
  DecisionPayload,
  AgentCritiquePayload,
  AgentLearningUpdatePayload,
  AgentMemoryWritePayload,
  AgentProposalPayload,
  ArbiterDecisionPayload,
  CouncilConflictPayload,
  CouncilVotePayload,
  ExecutionCandidatePayload,
  ExecutionIntentPayload,
  LearningUpdatePayload,
  MarketTickPayload,
  MemoryWritePayload,
  MindStatePayload,
  MissionEvent,
  OutcomePayload,
  PerceptionPayload,
  PromotionGatePayload,
  RiskVetoPayload,
  StrategyVersionPayload
} from "@mission-control/core";

export interface AgentState {
  agentId: string;
  agentName: string;
  role: string;
  currentProposal?: AgentProposalPayload;
  currentVoteWeight?: number;
  currentLearning?: AgentLearningUpdatePayload;
  currentMindBias?: AgentProposalPayload["mind_bias"];
  memories: AgentMemoryWritePayload[];
  lastError?: string;
}

interface MissionStore {
  connected: boolean;
  events: MissionEvent[];
  market?: MarketTickPayload;
  perception?: PerceptionPayload;
  mindState?: MindStatePayload;
  outcome?: OutcomePayload;
  memoryStream: MemoryWritePayload[];
  decisions: DecisionPayload[];
  counterfactuals: CounterfactualPayload[];
  learningUpdates: LearningUpdatePayload[];
  strategyVersions: StrategyVersionPayload[];
  promotionGates: PromotionGatePayload[];
  agents: Record<string, AgentState>;
  agentProposals: AgentProposalPayload[];
  agentCritiques: AgentCritiquePayload[];
  councilVotes: CouncilVotePayload[];
  councilConflicts: CouncilConflictPayload[];
  arbiterDecisions: ArbiterDecisionPayload[];
  executionCandidates: ExecutionCandidatePayload[];
  executionIntents: ExecutionIntentPayload[];
  riskVetoes: RiskVetoPayload[];
  agentMemories: AgentMemoryWritePayload[];
  agentLearningUpdates: AgentLearningUpdatePayload[];
  councilConflictScore: number;
  activeCouncilSessionId: string | null;
  setConnected: (connected: boolean) => void;
  ingest: (event: MissionEvent) => void;
}

const MAX_EVENTS = 300;
const MAX_STREAM = 80;

export const useMissionStore = create<MissionStore>((set) => ({
  connected: false,
  events: [],
  memoryStream: [],
  decisions: [],
  counterfactuals: [],
  learningUpdates: [],
  strategyVersions: [],
  promotionGates: [],
  agents: {},
  agentProposals: [],
  agentCritiques: [],
  councilVotes: [],
  councilConflicts: [],
  arbiterDecisions: [],
  executionCandidates: [],
  executionIntents: [],
  riskVetoes: [],
  agentMemories: [],
  agentLearningUpdates: [],
  councilConflictScore: 0,
  activeCouncilSessionId: null,
  setConnected: (connected) => set({ connected }),
  ingest: (event) =>
    set((state) => {
      const next: Partial<MissionStore> = {
        events: [...state.events, event].slice(-MAX_EVENTS)
      };
      if (event.type === "MARKET_TICK") {
        next.market = event.payload;
      }
      if (event.type === "PERCEPTION_UPDATE") {
        next.perception = event.payload;
      }
      if (event.type === "MIND_STATE_UPDATE") {
        next.mindState = event.payload;
      }
      if (event.type === "DECISION_EVENT") {
        next.decisions = [...state.decisions, event.payload].slice(-MAX_STREAM);
      }
      if (event.type === "OUTCOME_EVENT") {
        next.outcome = event.payload;
      }
      if (event.type === "MEMORY_WRITE") {
        next.memoryStream = [...state.memoryStream, event.payload].slice(-MAX_STREAM);
      }
      if (event.type === "COUNTERFACTUAL_EVENT") {
        next.counterfactuals = [...state.counterfactuals, event.payload].slice(-MAX_STREAM);
      }
      if (event.type === "LEARNING_UPDATE") {
        next.learningUpdates = [...state.learningUpdates, event.payload].slice(-MAX_STREAM);
      }
      if (event.type === "STRATEGY_VERSION_EVENT") {
        next.strategyVersions = [...state.strategyVersions, event.payload].slice(-MAX_STREAM);
      }
      if (event.type === "PROMOTION_GATE_EVENT") {
        next.promotionGates = [...state.promotionGates, event.payload].slice(-MAX_STREAM);
      }
      if (event.type === "AGENT_PROPOSAL") {
        const agents = { ...state.agents };
        agents[event.payload.agent_id] = {
          ...(agents[event.payload.agent_id] ?? {
            agentId: event.payload.agent_id,
            agentName: event.payload.agent_name,
            role: event.payload.role,
            memories: []
          }),
          agentId: event.payload.agent_id,
          agentName: event.payload.agent_name,
          role: event.payload.role,
          currentProposal: event.payload,
          currentMindBias: event.payload.mind_bias
        };
        next.agents = agents;
        next.agentProposals = [...state.agentProposals, event.payload].slice(-MAX_STREAM);
      }
      if (event.type === "AGENT_CRITIQUE") {
        next.agentCritiques = [...state.agentCritiques, event.payload].slice(-MAX_STREAM);
      }
      if (event.type === "COUNCIL_CONFLICT_UPDATE") {
        next.councilConflicts = [...state.councilConflicts, event.payload].slice(-MAX_STREAM);
        next.councilConflictScore = event.payload.conflict_score;
        next.activeCouncilSessionId = event.payload.council_id;
      }
      if (event.type === "COUNCIL_VOTE") {
        const agents = { ...state.agents };
        for (const vote of event.payload.votes) {
          const previous = agents[vote.agent_id] ?? {
            agentId: vote.agent_id,
            agentName: vote.agent_id,
            role: "Council participant",
            memories: []
          };
          agents[vote.agent_id] = {
            ...previous,
            currentVoteWeight: vote.weight
          };
        }
        next.agents = agents;
        next.councilVotes = [...state.councilVotes, event.payload].slice(-MAX_STREAM);
        next.councilConflictScore = event.payload.conflict_score;
        next.activeCouncilSessionId = event.payload.council_id;
      }
      if (event.type === "RISK_VETO") {
        next.riskVetoes = [...state.riskVetoes, event.payload].slice(-MAX_STREAM);
        next.activeCouncilSessionId = event.payload.council_id;
      }
      if (event.type === "ARBITER_DECISION") {
        next.arbiterDecisions = [...state.arbiterDecisions, event.payload].slice(-MAX_STREAM);
      }
      if (event.type === "EXECUTION_CANDIDATE") {
        next.executionCandidates = [...state.executionCandidates, event.payload].slice(-MAX_STREAM);
      }
      if (event.type === "EXECUTION_INTENT") {
        next.executionIntents = [...state.executionIntents, event.payload].slice(-MAX_STREAM);
      }
      if (event.type === "AGENT_MEMORY_WRITE") {
        const agents = { ...state.agents };
        const previous = agents[event.payload.agent_id] ?? {
          agentId: event.payload.agent_id,
          agentName: event.payload.agent_id,
          role: "Council participant",
          memories: []
        };
        agents[event.payload.agent_id] = {
          ...previous,
          memories: [...previous.memories, event.payload].slice(-10)
        };
        next.agents = agents;
        next.agentMemories = [...state.agentMemories, event.payload].slice(-MAX_STREAM);
      }
      if (event.type === "AGENT_LEARNING_UPDATE") {
        const agents = { ...state.agents };
        const previous = agents[event.payload.agent_id] ?? {
          agentId: event.payload.agent_id,
          agentName: event.payload.agent_id,
          role: "Council participant",
          memories: []
        };
        agents[event.payload.agent_id] = {
          ...previous,
          currentLearning: event.payload,
          currentVoteWeight: event.payload.updated_vote_weight
        };
        next.agents = agents;
        next.agentLearningUpdates = [...state.agentLearningUpdates, event.payload].slice(-MAX_STREAM);
      }
      if (event.type === "AGENT_ERROR") {
        const agents = { ...state.agents };
        const previous = agents[event.payload.agent_id] ?? {
          agentId: event.payload.agent_id,
          agentName: event.payload.agent_name,
          role: "Council participant",
          memories: []
        };
        agents[event.payload.agent_id] = {
          ...previous,
          lastError: event.payload.message
        };
        next.agents = agents;
      }
      return next;
    })
}));
