import { useMissionStore } from "../../store/missionStore";

export function AgentDebateTimeline() {
  const proposals = useMissionStore((state) => state.agentProposals);
  const critiques = useMissionStore((state) => state.agentCritiques);
  const votes = useMissionStore((state) => state.councilVotes);
  const vetoes = useMissionStore((state) => state.riskVetoes);
  const decisions = useMissionStore((state) => state.arbiterDecisions);
  const items = [
    ...proposals.slice(-6).map((item) => ({ time: item.timestamp, kind: "proposal", text: `${item.agent_name}: ${item.proposal.action}` })),
    ...critiques.slice(-6).map((item) => ({ time: item.timestamp, kind: "critique", text: `${item.critic_agent_id} -> ${item.target_agent_id}: ${item.critique}` })),
    ...votes.slice(-3).map((item) => ({ time: item.timestamp, kind: "vote", text: `Consensus ${item.consensus_action} (${Math.round(item.consensus_score * 100)}%)` })),
    ...vetoes.slice(-3).map((item) => ({ time: item.timestamp, kind: "veto", text: item.vetoed ? item.reason ?? "Risk veto" : "No veto" })),
    ...decisions.slice(-3).map((item) => ({ time: item.timestamp, kind: "arbiter", text: `Arbiter ${item.final_action}: ${item.arbiter_reasoning}` }))
  ].sort((a, b) => a.time - b.time).slice(-12);

  return (
    <section className="card debate-card">
      <p className="eyebrow">Agent Debate Timeline</p>
      <div className="debate-list">
        {items.map((item, index) => (
          <article key={`${item.kind}-${item.time}-${index}`}>
            <span>{item.kind}</span>
            <p>{item.text}</p>
          </article>
        ))}
        {items.length === 0 ? <p className="small-note">Waiting for proposal, critique, vote and arbitration events.</p> : null}
      </div>
    </section>
  );
}
