import { useMissionStore } from "../../store/missionStore";

export function AgentMemoryPanel() {
  const memories = useMissionStore((state) => state.agentMemories);
  return (
    <section className="card">
      <p className="eyebrow">Agent Memory</p>
      <ul className="audit-list">
        {memories.slice(-6).map((memory) => (
          <li key={memory.key}>
            <strong>{memory.agent_id}</strong>: {memory.summary}
          </li>
        ))}
      </ul>
      {memories.length === 0 ? <p className="small-note">Waiting for agent-specific memory writes.</p> : null}
    </section>
  );
}
