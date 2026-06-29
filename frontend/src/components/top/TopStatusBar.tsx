import { useMissionStore } from "../../store/missionStore";

export function TopStatusBar({ connected }: { connected: boolean }) {
  const mindState = useMissionStore((state) => state.mindState);
  const market = useMissionStore((state) => state.market);

  return (
    <header className="top-status">
      <div className="brand">Mission Control V4</div>
      <div className="status-pill">Phase {mindState?.activeState ?? "OBSERVING"}</div>
      <div className="status-pill">Market {market ? `${market.symbol} ${market.markPrice}` : "waiting"}</div>
      <div className="status-pill">Stability {Math.round((mindState?.stabilityScore ?? 0) * 100)}%</div>
      <div className={`status-pill ${connected ? "ok" : "warn"}`}>{connected ? "stream online" : "reconnecting"}</div>
    </header>
  );
}
