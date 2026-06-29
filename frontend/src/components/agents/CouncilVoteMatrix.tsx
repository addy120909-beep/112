import type { CouncilAction } from "@mission-control/core";
import { useMissionStore } from "../../store/missionStore";

const ACTIONS: CouncilAction[] = ["BUY", "SELL", "WAIT", "REDUCE_RISK", "OBSERVE"];

export function CouncilVoteMatrix() {
  const vote = useMissionStore((state) => state.councilVotes[state.councilVotes.length - 1]);
  return (
    <section className="card">
      <p className="eyebrow">Council Vote Matrix</p>
      <div className="vote-matrix">
        <div className="vote-row vote-header">
          <span>Agent</span>
          {ACTIONS.map((action) => (
            <span key={action}>{action}</span>
          ))}
        </div>
        {(vote?.votes ?? []).map((item) => (
          <div className="vote-row" key={item.agent_id}>
            <strong>{item.agent_id}</strong>
            {ACTIONS.map((action) => (
              <span className={item.action === action ? "vote-win" : ""} key={action}>
                {item.action === action ? item.weight.toFixed(2) : "-"}
              </span>
            ))}
          </div>
        ))}
      </div>
      <p className="small-note">
        {vote ? `Consensus ${vote.consensus_action} at ${Math.round(vote.consensus_score * 100)}%.` : "Waiting for council votes."}
      </p>
    </section>
  );
}
