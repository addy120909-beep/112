import type { AgentCritiquePayload, AgentMemoryWritePayload, AgentProposalPayload } from "@mission-control/core";

export interface AgentMemoryPersistence {
  append(agentId: string, memory: AgentMemoryWritePayload): void;
  recent(agentId: string, limit: number): AgentMemoryWritePayload[];
}

export class InMemoryAgentMemoryPersistence implements AgentMemoryPersistence {
  private readonly memories = new Map<string, AgentMemoryWritePayload[]>();

  append(agentId: string, memory: AgentMemoryWritePayload): void {
    const list = this.memories.get(agentId) ?? [];
    list.push(memory);
    if (list.length > 200) {
      list.shift();
    }
    this.memories.set(agentId, list);
  }

  recent(agentId: string, limit: number): AgentMemoryWritePayload[] {
    return (this.memories.get(agentId) ?? []).slice(-limit);
  }
}

export class AgentMemoryStore {
  constructor(private readonly persistence: AgentMemoryPersistence = new InMemoryAgentMemoryPersistence()) {}

  refs(agentId: string): string[] {
    return this.persistence.recent(agentId, 3).map((memory) => memory.key);
  }

  rememberProposal(councilId: string, proposal: AgentProposalPayload, linkedEventIds: string[] = []): AgentMemoryWritePayload {
    const memory: AgentMemoryWritePayload = {
      agent_id: proposal.agent_id,
      memory_type: "proposal_history",
      key: `${councilId}:${proposal.agent_id}:proposal:${proposal.timestamp}`,
      summary: `${proposal.agent_name} proposed ${proposal.proposal.action} with confidence ${proposal.proposal.confidence}.`,
      linked_event_ids: linkedEventIds,
      importance: Math.max(0.2, proposal.proposal.confidence)
    };
    this.persistence.append(proposal.agent_id, memory);
    return memory;
  }

  rememberCritique(councilId: string, critique: AgentCritiquePayload, linkedEventIds: string[] = []): AgentMemoryWritePayload {
    const memory: AgentMemoryWritePayload = {
      agent_id: critique.critic_agent_id,
      memory_type: "critique_history",
      key: `${councilId}:${critique.critic_agent_id}:critique:${critique.timestamp}:${critique.target_agent_id}`,
      summary: `Critiqued ${critique.target_agent_id}: ${critique.critique}`,
      linked_event_ids: linkedEventIds,
      importance: Math.max(0.15, critique.objection_level)
    };
    this.persistence.append(critique.critic_agent_id, memory);
    return memory;
  }
}
