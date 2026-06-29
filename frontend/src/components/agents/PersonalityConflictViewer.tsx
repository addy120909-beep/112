import { useMissionStore } from "../../store/missionStore";

export function PersonalityConflictViewer() {
  const conflict = useMissionStore((state) => state.councilConflicts[state.councilConflicts.length - 1]);
  const score = conflict?.conflict_score ?? 0;
  return (
    <section className="card">
      <p className="eyebrow">Personality Conflict</p>
      <div className="conflict-meter">
        <span style={{ width: `${Math.round(score * 100)}%` }} />
      </div>
      <div className="metric-grid">
        <Metric label="Conflict" value={`${Math.round(score * 100)}%`} />
        <Metric label="Dissenters" value={`${conflict?.disagreeing_agents.length ?? 0}`} />
      </div>
      <p className="small-note">{conflict?.reasons.join(" / ") ?? "Waiting for council disagreement signals."}</p>
    </section>
  );
}

function Metric({ label, value }: { label: string; value: string }) {
  return (
    <div className="metric">
      <span>{label}</span>
      <strong>{value}</strong>
    </div>
  );
}
