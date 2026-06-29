import type { EventType } from "@mission-control/core";

export interface GatewayConfig {
  host: string;
  port: number;
  replaySize: number;
  maxBufferedAmount: number;
  defaultSubscriptions: EventType[];
}

export function loadConfig(): GatewayConfig {
  return {
    host: process.env.GATEWAY_HOST ?? "0.0.0.0",
    port: Number(process.env.GATEWAY_PORT ?? 8787),
    replaySize: Number(process.env.EVENT_REPLAY_SIZE ?? 500),
    maxBufferedAmount: Number(process.env.WS_MAX_BUFFERED_AMOUNT ?? 1_000_000),
    defaultSubscriptions: [
      "MARKET_TICK",
      "PERCEPTION_UPDATE",
      "MIND_STATE_UPDATE",
      "DECISION_EVENT",
      "OUTCOME_EVENT",
      "MEMORY_WRITE",
      "COUNTERFACTUAL_EVENT",
      "LEARNING_UPDATE",
      "STRATEGY_VERSION_EVENT",
      "PROMOTION_GATE_EVENT",
      "AGENT_PROPOSAL",
      "AGENT_CRITIQUE",
      "COUNCIL_VOTE",
      "COUNCIL_CONFLICT_UPDATE",
      "RISK_VETO",
      "ARBITER_DECISION",
      "EXECUTION_CANDIDATE",
      "EXECUTION_INTENT",
      "AGENT_MEMORY_WRITE",
      "AGENT_LEARNING_UPDATE",
      "AGENT_ERROR",
      "SYSTEM_ERROR",
      "CLIENT_SUBSCRIBED",
      "UNKNOWN_EVENT"
    ]
  };
}
