import { useMissionStore } from "../../store/missionStore";

export function BottomEpisodeTimeline() {
  const decisions = useMissionStore((state) => state.decisions);

  return (
    <footer className="timeline">
      {decisions.slice(-8).map((decision, index) => (
        <article className="episode-card" key={`${decision.timestamp}-${index}`}>
          <span>{new Date(decision.timestamp).toLocaleTimeString()}</span>
          <strong>{decision.action}</strong>
          <p>{decision.reasoning}</p>
        </article>
      ))}
    </footer>
  );
}
