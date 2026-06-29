import { useMissionStore } from "../../store/missionStore";
import type { AgentProposalPayload } from "@mission-control/core";
import { AgentAvatarCard } from "./AgentAvatarCard";
import { AgentProposalCard } from "./AgentProposalCard";
import { ArbiterDecisionCard } from "./ArbiterDecisionCard";
import { CouncilVoteMatrix } from "./CouncilVoteMatrix";
import { PersonalityConflictViewer } from "./PersonalityConflictViewer";
import { RiskVetoBanner } from "./RiskVetoBanner";

export function MultiAgentCouncilPanel() {
  const agents = useMissionStore((state) => Object.values(state.agents));
  const proposals = useMissionStore((state) => state.agentProposals);
  const latestProposals = latestByAgent(proposals);
  return (
    <section className="council-grid">
      <section className="card council-roster">
        <p className="eyebrow">Multi-Agent Strategy Council</p>
        <div className="agent-roster">
          {agents.map((agent) => (
            <AgentAvatarCard agent={agent} key={agent.agentId} />
          ))}
        </div>
        {agents.length === 0 ? <p className="small-note">Waiting for council agents to speak.</p> : null}
      </section>
      <section className="card council-proposals">
        <p className="eyebrow">Current Proposals</p>
        <div className="proposal-grid">
          {latestProposals.map((proposal) => (
            <AgentProposalCard proposal={proposal} key={proposal.agent_id} />
          ))}
        </div>
        {latestProposals.length === 0 ? <p className="small-note">No proposal events yet.</p> : null}
      </section>
      <PersonalityConflictViewer />
      <CouncilVoteMatrix />
      <RiskVetoBanner />
      <ArbiterDecisionCard />
    </section>
  );
}

function latestByAgent(proposals: AgentProposalPayload[]) {
  const map = new Map<string, AgentProposalPayload>();
  for (const proposal of proposals) {
    map.set(proposal.agent_id, proposal);
  }
  return [...map.values()];
}
