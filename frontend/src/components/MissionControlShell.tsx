import { useEffect } from "react";
import { connectMissionStream } from "../stream/connectStream";
import { useMissionStore } from "../store/missionStore";
import { BottomEpisodeTimeline } from "./timeline/BottomEpisodeTimeline";
import { CenterStage } from "./center/CenterStage";
import { LeftPanel } from "./left/LeftPanel";
import { RightPanel } from "./right/RightPanel";
import { TopStatusBar } from "./top/TopStatusBar";
import { FailureReplayPanel } from "./learning/FailureReplayPanel";
import { LearningAuditPanel } from "./learning/LearningAuditPanel";
import { StrategyEvolutionTree } from "./learning/StrategyEvolutionTree";
import { AgentDebateTimeline } from "./agents/AgentDebateTimeline";
import { AgentMemoryPanel } from "./agents/AgentMemoryPanel";
import { AgentPerformanceChart } from "./agents/AgentPerformanceChart";
import { MultiAgentCouncilPanel } from "./agents/MultiAgentCouncilPanel";

export function MissionControlShell() {
  useEffect(() => connectMissionStream(), []);
  const connected = useMissionStore((state) => state.connected);

  return (
    <main className="mission-shell">
      <TopStatusBar connected={connected} />
      <section className="mission-grid">
        <LeftPanel />
        <CenterStage />
        <RightPanel />
      </section>
      <section className="learning-grid">
        <LearningAuditPanel />
        <StrategyEvolutionTree />
        <FailureReplayPanel />
      </section>
      <MultiAgentCouncilPanel />
      <section className="agent-grid">
        <AgentDebateTimeline />
        <AgentMemoryPanel />
        <AgentPerformanceChart />
      </section>
      <BottomEpisodeTimeline />
    </main>
  );
}
