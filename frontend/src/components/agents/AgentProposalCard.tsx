import type { AgentProposalPayload } from "@mission-control/core";

export function AgentProposalCard({ proposal }: { proposal: AgentProposalPayload }) {
  return (
    <article className="proposal-card">
      <div className="proposal-head">
        <strong>{proposal.agent_name}</strong>
        <span>{proposal.proposal.action}</span>
      </div>
      <p>{proposal.proposal.reasoning}</p>
      <div className="mini-metrics">
        <span>Confidence {percent(proposal.proposal.confidence)}</span>
        <span>Risk {percent(proposal.proposal.risk_score)}</span>
        <span>Reward {proposal.proposal.expected_reward.toFixed(2)}</span>
      </div>
    </article>
  );
}

function percent(value: number): string {
  return `${Math.round(value * 100)}%`;
}
