import { useMissionStore } from "../../store/missionStore";

export function ArbiterDecisionCard() {
  const decision = useMissionStore((state) => state.arbiterDecisions[state.arbiterDecisions.length - 1]);
  const intent = useMissionStore((state) => state.executionIntents[state.executionIntents.length - 1]);
  return (
    <section className="card arbiter-card">
      <p className="eyebrow">Chief Arbiter Decision</p>
      <h2>{decision?.final_action ?? "WAIT"}</h2>
      <p>{decision?.arbiter_reasoning ?? "Waiting for council arbitration."}</p>
      <div className="metric-grid">
        <Metric label="Confidence" value={decision ? percent(decision.confidence) : "-"} />
        <Metric label="Consensus" value={decision ? percent(decision.council_consensus) : "-"} />
        <Metric label="Conflict" value={decision ? percent(decision.internal_conflict) : "-"} />
        <Metric label="Candidate" value={decision?.execution_candidate ? "shadow" : "blocked"} />
        <Metric label="Dry Run" value={intent ? intent.status : "off"} />
        <Metric label="Execution" value={intent ? "blocked" : "none"} />
      </div>
      {intent ? (
        <p className="small-note">
          Stage 1 audit intent: {intent.intent_id}. execution_allowed={String(intent.execution_allowed)}
        </p>
      ) : null}
      <p className="small-note">
        Winners: {decision?.winning_agents.join(", ") || "-"} / Dissenters: {decision?.dissenting_agents.join(", ") || "-"}
      </p>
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
