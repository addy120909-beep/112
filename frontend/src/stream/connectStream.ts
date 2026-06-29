import type { MissionEvent } from "@mission-control/core";
import { useMissionStore } from "../store/missionStore";

interface GatewayEnvelope {
  kind: "hello" | "event" | "replay" | "subscribed" | "error" | "pong";
  event?: MissionEvent;
  events?: MissionEvent[];
}

export function connectMissionStream(): () => void {
  const wsUrl = import.meta.env.VITE_GATEWAY_WS_URL ?? "ws://localhost:8787/ws";
  let closedByClient = false;
  let socket: WebSocket | undefined;
  let retryTimer: number | undefined;

  const connect = () => {
    socket = new WebSocket(wsUrl);
    socket.onopen = () => {
      useMissionStore.getState().setConnected(true);
      socket?.send(
        JSON.stringify({
          action: "subscribe",
          eventTypes: [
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
          ],
          type: "SUBSCRIBE",
          channels: ["agents", "council", "risk", "learning", "mind", "market", "memory", "decision"]
        })
      );
    };
    socket.onmessage = (message) => {
      try {
        const envelope = JSON.parse(message.data) as GatewayEnvelope;
        if (envelope.kind === "hello" || envelope.kind === "replay") {
          envelope.events?.forEach((event) => useMissionStore.getState().ingest(event));
        }
        if (envelope.kind === "event" && envelope.event) {
          useMissionStore.getState().ingest(envelope.event);
        }
      } catch (error) {
        console.error("Bad gateway message", error);
      }
    };
    socket.onclose = () => {
      useMissionStore.getState().setConnected(false);
      if (!closedByClient) {
        retryTimer = window.setTimeout(connect, 1500);
      }
    };
    socket.onerror = () => {
      socket?.close();
    };
  };

  connect();

  return () => {
    closedByClient = true;
    if (retryTimer) {
      window.clearTimeout(retryTimer);
    }
    socket?.close();
  };
}
