import type { AgentState } from "../../store/missionStore";

export function AgentAvatarCard({ agent }: { agent: AgentState }) {
  const proposal = agent.currentProposal?.proposal;
  return (
    <article className="agent-avatar-card">
      <div className="agent-avatar">{agent.agentName.slice(0, 2)}</div>
      <div>
        <strong>{agent.agentName}</strong>
        <p>{agent.role}</p>
        <span>{proposal?.action ?? "OBSERVE"} / confidence {percent(proposal?.confidence ?? 0)}</span>
        {agent.lastError ? <small className="agent-error">{agent.lastError}</small> : null}
      </div>
    </article>
  );
}

function percent(value: number): string {
  return `${Math.round(value * 100)}%`;
}
