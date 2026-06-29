import type {
  AgentCritiquePayload,
  AgentLearningUpdatePayload,
  AgentMemoryWritePayload,
  AgentProposalPayload,
  ArbiterDecisionPayload,
  CouncilVotePayload,
  ExecutionCandidatePayload,
  RiskVetoPayload,
  StrategyVersionPayload
} from "@mission-control/core";

export interface CouncilResult {
  councilId: string;
  proposals: AgentProposalPayload[];
  critiques: AgentCritiquePayload[];
  conflict: {
    council_id: string;
    timestamp: number;
    conflict_score: number;
    disagreeing_agents: string[];
    reasons: string[];
  };
  vote: CouncilVotePayload;
  riskVeto: RiskVetoPayload;
  arbiterDecision: ArbiterDecisionPayload;
  executionCandidate?: ExecutionCandidatePayload;
  agentMemoryWrites: AgentMemoryWritePayload[];
  agentLearningUpdates: AgentLearningUpdatePayload[];
  strategyVersion: StrategyVersionPayload;
  agentErrors: Array<{
    agent_id: string;
    agent_name: string;
    stage: "proposal" | "critique" | "vote" | "veto" | "arbitration" | "memory" | "learning";
    message: string;
    recoverable: boolean;
    fallback_action: "BUY" | "SELL" | "WAIT" | "REDUCE_RISK" | "OBSERVE" | "SAFE_MODE";
  }>;
}
