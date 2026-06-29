# Frontend Agent UI V4.2

Frontend additions are observation-only.

Components:

- `MultiAgentCouncilPanel`
- `AgentAvatarCard`
- `AgentProposalCard`
- `AgentDebateTimeline`
- `PersonalityConflictViewer`
- `CouncilVoteMatrix`
- `RiskVetoBanner`
- `ArbiterDecisionCard`
- `AgentMemoryPanel`
- `AgentPerformanceChart`

Store additions:

- `agents`
- `agentProposals`
- `agentCritiques`
- `councilVotes`
- `councilConflicts`
- `arbiterDecisions`
- `executionCandidates`
- `riskVetoes`
- `agentMemories`
- `agentLearningUpdates`
- `councilConflictScore`
- `activeCouncilSessionId`

The UI must not add buy, sell, open, close, leverage, or manual execution controls.

Placement:

- Council panel sits below existing V4 learning panels.
- Debate, memory and performance cards sit in a separate read-only agent grid.
- Bottom timeline remains an episode stream, not a debug log console.
