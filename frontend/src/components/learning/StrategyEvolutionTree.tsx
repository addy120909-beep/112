import { useMissionStore } from "../../store/missionStore";

export function StrategyEvolutionTree() {
  const versions = useMissionStore((state) => state.strategyVersions);

  return (
    <section className="card evolution-tree">
      <p className="eyebrow">Strategy Evolution Tree</p>
      <div className="version-list">
        {versions.slice(-6).map((version) => (
          <article className="version-node" key={version.version}>
            <div>
              <strong>{version.version}</strong>
              <span>{version.status}</span>
            </div>
            <p>{version.reason}</p>
            <small>
              delta {version.performanceDelta.toFixed(4)} / execution {version.executionApproved ? "approved" : "blocked"}
            </small>
          </article>
        ))}
        {versions.length === 0 ? <p className="small-note">Waiting for shadow strategy versions.</p> : null}
      </div>
    </section>
  );
}
