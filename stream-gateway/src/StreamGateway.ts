import { createServer, IncomingMessage, ServerResponse } from "node:http";
import { randomUUID } from "node:crypto";
import type { EventType, MissionEvent } from "@mission-control/core";
import { EventBus, createEvent, isKnownEventType } from "@mission-control/core";
import { WebSocket, WebSocketServer } from "ws";
import { GatewayConfig } from "./config";
import { EventReplayBuffer } from "./EventReplayBuffer";
import { ClientSession, SubscriptionRegistry } from "./SubscriptionRegistry";

interface ClientMessage {
  action?: "subscribe" | "replay" | "ping";
  type?: "SUBSCRIBE" | "REPLAY" | "PING";
  eventTypes?: string[];
  channels?: string[];
  limit?: number;
}

export class StreamGateway {
  private readonly bus: EventBus;
  private readonly replayBuffer: EventReplayBuffer;
  private readonly registry = new SubscriptionRegistry();
  private readonly server = createServer((request, response) => void this.handleHttp(request, response));
  private readonly wss = new WebSocketServer({ server: this.server, path: "/ws" });
  private heartbeat?: NodeJS.Timeout;

  constructor(private readonly config: GatewayConfig) {
    this.bus = new EventBus(config.replaySize);
    this.replayBuffer = new EventReplayBuffer(config.replaySize);
    this.bus.subscribe((event) => {
      this.replayBuffer.push(event);
      this.broadcast(event);
    });
    this.wss.on("connection", (socket) => this.handleConnection(socket));
  }

  listen(): void {
    this.server.listen(this.config.port, this.config.host, () => {
      console.log(`Stream gateway listening on http://${this.config.host}:${this.config.port}`);
    });
    this.heartbeat = setInterval(() => {
      for (const client of this.registry.all()) {
        this.safeSend(client, { kind: "pong", timestamp: new Date().toISOString() });
      }
    }, 15000);
  }

  private async handleHttp(request: IncomingMessage, response: ServerResponse): Promise<void> {
    if (request.method === "GET" && request.url === "/health") {
      this.json(response, 200, { ok: true, clients: this.registry.count() });
      return;
    }

    if (request.method === "GET" && request.url?.startsWith("/replay")) {
      this.json(response, 200, { events: this.replayBuffer.last() });
      return;
    }

    if (request.method === "POST" && request.url === "/events") {
      const body = await readBody(request);
      try {
        const event = JSON.parse(body) as MissionEvent;
        const accepted = this.ingest(event);
        this.json(response, 202, { accepted: true, eventId: accepted.id, type: accepted.type });
      } catch (error) {
        const message = error instanceof Error ? error.message : "invalid_json";
        const fallback = this.ingest(
          createEvent("SYSTEM_ERROR", "stream_gateway", {
            message,
            recoverable: true
          }) as MissionEvent
        );
        this.json(response, 400, { accepted: false, eventId: fallback.id, error: message });
      }
      return;
    }

    this.json(response, 404, { error: "not_found" });
  }

  private handleConnection(socket: WebSocket): void {
    const clientId = randomUUID();
    const client: ClientSession = {
      id: clientId,
      socket,
      subscriptions: new Set(this.config.defaultSubscriptions)
    };
    this.registry.add(client);
    this.safeSend(client, {
      kind: "hello",
      clientId,
      events: this.replayBuffer.last(50)
    });

    socket.on("message", (raw) => {
      this.handleClientMessage(client, raw.toString());
    });

    socket.on("close", () => {
      this.registry.remove(clientId);
    });

    socket.on("error", (error) => {
      this.registry.remove(clientId);
      this.ingest(
        createEvent("SYSTEM_ERROR", "stream_gateway", {
          message: `client_socket_error:${error.message}`,
          recoverable: true
        }) as MissionEvent
      );
    });
  }

  private handleClientMessage(client: ClientSession, raw: string): void {
    try {
      const message = JSON.parse(raw) as ClientMessage;
      const command = message.action ?? normalizeCommand(message.type);
      if (command === "subscribe") {
        const requested = [...(message.eventTypes ?? []), ...eventTypesForChannels(message.channels ?? [])];
        const eventTypes = requested.filter(isKnownEventType);
        this.registry.update(client.id, eventTypes.length ? eventTypes : this.config.defaultSubscriptions);
        this.ingest(
          createEvent("CLIENT_SUBSCRIBED", "stream_gateway", {
            clientId: client.id,
            eventTypes: [...client.subscriptions]
          }) as MissionEvent
        );
        this.safeSend(client, { kind: "subscribed", eventTypes: [...client.subscriptions] });
        return;
      }
      if (command === "replay") {
        const replayTypes = eventTypesForMessage(message, this.config.defaultSubscriptions);
        const events = this.replayBuffer.last(message.limit ?? 50).filter((event) => replayTypes.includes(event.type));
        this.safeSend(client, { kind: "replay", events });
        return;
      }
      if (command === "ping") {
        this.safeSend(client, { kind: "pong", timestamp: new Date().toISOString() });
      }
    } catch (error) {
      this.safeSend(client, { kind: "error", error: error instanceof Error ? error.message : "bad_client_message" });
    }
  }

  private ingest(event: MissionEvent): MissionEvent {
    return this.bus.publish(event);
  }

  private broadcast(event: MissionEvent): void {
    for (const client of this.registry.matching(event)) {
      this.safeSend(client, { kind: "event", event });
    }
  }

  private safeSend(client: ClientSession, payload: unknown): void {
    if (client.socket.readyState !== WebSocket.OPEN) {
      return;
    }
    if (client.socket.bufferedAmount > this.config.maxBufferedAmount) {
      client.socket.close(1013, "backpressure_limit_exceeded");
      this.registry.remove(client.id);
      return;
    }
    client.socket.send(JSON.stringify(payload), (error) => {
      if (error) {
        this.registry.remove(client.id);
      }
    });
  }

  private json(response: ServerResponse, status: number, body: unknown): void {
    response.writeHead(status, { "content-type": "application/json; charset=utf-8", "access-control-allow-origin": "*" });
    response.end(JSON.stringify(body));
  }
}

function readBody(request: IncomingMessage): Promise<string> {
  return new Promise((resolve, reject) => {
    let body = "";
    request.on("data", (chunk) => {
      body += chunk;
      if (body.length > 1_000_000) {
        reject(new Error("request_body_too_large"));
        request.destroy();
      }
    });
    request.on("end", () => resolve(body));
    request.on("error", reject);
  });
}

function normalizeCommand(type: ClientMessage["type"]): ClientMessage["action"] | undefined {
  if (type === "SUBSCRIBE") {
    return "subscribe";
  }
  if (type === "REPLAY") {
    return "replay";
  }
  if (type === "PING") {
    return "ping";
  }
  return undefined;
}

function eventTypesForChannels(channels: string[]): string[] {
  const mapping: Record<string, string[]> = {
    all: [],
    market: ["MARKET_TICK"],
    mind: ["PERCEPTION_UPDATE", "MIND_STATE_UPDATE"],
    decision: ["DECISION_EVENT", "ARBITER_DECISION", "EXECUTION_CANDIDATE", "EXECUTION_INTENT"],
    memory: ["MEMORY_WRITE", "AGENT_MEMORY_WRITE"],
    learning: ["LEARNING_UPDATE", "STRATEGY_VERSION_EVENT", "PROMOTION_GATE_EVENT", "AGENT_LEARNING_UPDATE"],
    agents: ["AGENT_PROPOSAL", "AGENT_CRITIQUE", "AGENT_MEMORY_WRITE", "AGENT_LEARNING_UPDATE", "AGENT_ERROR"],
    council: ["COUNCIL_VOTE", "COUNCIL_CONFLICT_UPDATE", "ARBITER_DECISION", "EXECUTION_CANDIDATE", "EXECUTION_INTENT"],
    risk: ["RISK_VETO", "SYSTEM_ERROR"]
  };
  if (channels.includes("all")) {
    return [];
  }
  return channels.flatMap((channel) => mapping[channel] ?? []);
}

function eventTypesForMessage(message: ClientMessage, defaults: EventType[]): EventType[] {
  const requested = [...(message.eventTypes ?? []), ...eventTypesForChannels(message.channels ?? [])];
  const eventTypes = requested.filter(isKnownEventType);
  return eventTypes.length ? eventTypes : defaults;
}
