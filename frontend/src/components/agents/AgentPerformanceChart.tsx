import { useMissionStore } from "../../store/missionStore";

export function AgentPerformanceChart() {
  const updates = useMissionStore((state) => state.agentLearningUpdates);
  const latestByAgent = new Map(updates.map((update) => [update.agent_id, update]));
  const rows = [...latestByAgent.values()];
  return (
    <section className="card">
      <p className="eyebrow">Agent Performance</p>
      <div className="performance-list">
        {rows.map((row) => (
          <article key={row.agent_id}>
            <span>{row.agent_id}</span>
            <div className="performance-bar">
              <i style={{ width: `${Math.round(row.updated_vote_weight * 100)}%` }} />
            </div>
            <strong>{Math.round(row.risk_adjusted_score * 100)}</strong>
          </article>
        ))}
      </div>
      {rows.length === 0 ? <p className="small-note">Waiting for agent learning metrics.</p> : null}
    </section>
  );
}
