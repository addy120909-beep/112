import { useMissionStore } from "../../store/missionStore";

export function LeftPanel() {
  const mindState = useMissionStore((state) => state.mindState);
  const memory = useMissionStore((state) => state.memoryStream);

  return (
    <aside className="panel left-panel">
      <section className="card dossier">
        <div className="avatar">AI</div>
        <div>
          <p className="eyebrow">AI Trader Dossier</p>
          <h2>TraderAgent</h2>
          <p>Persona: rational observer</p>
        </div>
      </section>
      <section className="card">
        <p className="eyebrow">Vital Signs</p>
        <div className="metric-grid">
          <Metric label="Confidence" value={`${Math.round((mindState?.confidence ?? 0) * 100)}%`} />
          <Metric label="Stability" value={`${Math.round((mindState?.stabilityScore ?? 0) * 100)}%`} />
          <Metric label="Memory Writes" value={`${memory.length}`} />
          <Metric label="Safe Mode" value={mindState?.safeMode ? "ON" : "OFF"} />
        </div>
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
