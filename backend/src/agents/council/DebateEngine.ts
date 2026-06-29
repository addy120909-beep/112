import type { AgentCritiquePayload } from "@mission-control/core";

export class DebateEngine {
  order(critiques: AgentCritiquePayload[]): AgentCritiquePayload[] {
    return [...critiques].sort((a, b) => a.timestamp - b.timestamp || b.objection_level - a.objection_level);
  }
}
