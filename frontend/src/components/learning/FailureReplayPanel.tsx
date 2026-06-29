import { useMissionStore } from "../../store/missionStore";

export function FailureReplayPanel() {
  const failures = useMissionStore((state) => state.learningUpdates.filter((item) => item.failedDecision));

  return (
    <section className="card failure-replay">
      <p className="eyebrow">Failure Replay</p>
      <ul className="audit-list">
        {failures.slice(-5).map((item) => (
          <li key={item.trajectoryId}>
            <strong>{item.failedDecision?.action}</strong> regret {Math.round((item.failedDecision?.regretScore ?? 0) * 100)}%.
            {" "}
            {item.failedDecision?.correctedBehavior}
          </li>
        ))}
      </ul>
      {failures.length === 0 ? <p className="small-note">No high-regret decision recorded yet.</p> : null}
    </section>
  );
}
