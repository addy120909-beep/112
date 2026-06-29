import { useMissionStore } from "../../store/missionStore";

export function LearningAuditPanel() {
  const updates = useMissionStore((state) => state.learningUpdates);
  const latest = updates[updates.length - 1];
  const trend = updates.slice(-8);

  return (
    <section className="card learning-panel">
      <p className="eyebrow">Learning Audit</p>
      <div className="metric-grid">
        <Metric label="Reward" value={latest ? percent(latest.reward.rewardScore) : "-"} />
        <Metric label="Final Score" value={latest ? percent(latest.reward.finalScore) : "-"} />
        <Metric label="Risk Penalty" value={latest ? percent(latest.reward.riskPenalty) : "-"} />
        <Metric label="Shadow Mode" value={latest?.shadowMode ? "ON" : "waiting"} />
      </div>
      <div className="score-strip">
        {trend.map((item) => (
          <span
            key={item.trajectoryId}
            className="score-bar"
            style={{ height: `${Math.max(8, item.reward.finalScore * 64)}px` }}
            title={`${item.suggestedVersion}: ${percent(item.reward.finalScore)}`}
          />
        ))}
      </div>
      <p className="small-note">{latest?.reward.explanation ?? "Waiting for the first learning trajectory."}</p>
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

function percent(value: number): string {
  return `${Math.round(value * 100)}%`;
}
