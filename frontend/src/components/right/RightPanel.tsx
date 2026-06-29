import { useMissionStore } from "../../store/missionStore";

export function RightPanel() {
  const perception = useMissionStore((state) => state.perception);
  const decisions = useMissionStore((state) => state.decisions);
  const events = useMissionStore((state) => state.events);
  const memory = useMissionStore((state) => state.memoryStream);

  return (
    <aside className="panel right-panel">
      <section className="card">
        <p className="eyebrow">Risk Monitor</p>
        <div className="metric-grid">
          <Metric label="Risk Signals" value={`${perception?.riskSignals.length ?? 0}`} />
          <Metric label="Events" value={`${events.length}`} />
          <Metric label="Decisions" value={`${decisions.length}`} />
          <Metric label="Memories" value={`${memory.length}`} />
        </div>
      </section>
      <section className="card">
        <p className="eyebrow">Learning Audit</p>
        <ul className="audit-list">
          {memory.slice(-6).map((item) => (
            <li key={`${item.key}-${item.summary}`}>{item.summary}</li>
          ))}
        </ul>
      </section>
    </aside>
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
