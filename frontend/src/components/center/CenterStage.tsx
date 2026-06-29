import { useMissionStore } from "../../store/missionStore";

export function CenterStage() {
  const perception = useMissionStore((state) => state.perception);
  const mind = useMissionStore((state) => state.mindState);
  const decision = useMissionStore((state) => state.decisions[state.decisions.length - 1]);
  const counterfactual = useMissionStore((state) => state.counterfactuals[state.counterfactuals.length - 1]);

  return (
    <section className="center-stage">
      <section className="card narrative">
        <p className="eyebrow">AI Self Narrative</p>
        <h1>{mind?.activeState ?? "OBSERVING"}</h1>
        <p>
          {decision?.narrative ??
            decision?.reasoning ??
            "Waiting for realtime events. Market, perception, mind-state and decision events will form the AI narrative here."}
        </p>
        <small>Next action: {decision?.action ?? "OBSERVE"}</small>
      </section>

      <section className="card perception-map">
        <p className="eyebrow">Market Perception / Cognition Map</p>
        <div className="chart-surface">
          <div className="wave" />
        </div>
        <div className="metric-grid">
          <Metric label="Regime" value={perception?.regimeType ?? "unknown"} />
          <Metric label="Trend" value={perception?.trendDirection ?? "unknown"} />
          <Metric label="Signal Quality" value={`${Math.round((perception?.signalQuality ?? 0) * 100)}%`} />
          <Metric label="Perception Confidence" value={`${Math.round((perception?.confidence ?? 0) * 100)}%`} />
        </div>
      </section>

      <section className="card">
        <p className="eyebrow">Counterfactual Reasoning</p>
        <p>{counterfactual?.conclusion ?? "Waiting for counterfactual event."}</p>
        <div className="metric-grid">
          <Metric label="If Trade Risk" value={counterfactual ? `${counterfactual.ifTrade.riskDelta}` : "-"} />
          <Metric label="If Wait Risk" value={counterfactual ? `${counterfactual.ifWait.riskDelta}` : "-"} />
          <Metric label="Regret Score" value={counterfactual ? `${Math.round(counterfactual.regretScore * 100)}` : "-"} />
        </div>
      </section>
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
