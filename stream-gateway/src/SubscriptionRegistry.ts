import type { EventType, MissionEvent } from "@mission-control/core";
import { WebSocket } from "ws";

export interface ClientSession {
  id: string;
  socket: WebSocket;
  subscriptions: Set<EventType>;
}

export class SubscriptionRegistry {
  private readonly clients = new Map<string, ClientSession>();

  add(client: ClientSession): void {
    this.clients.set(client.id, client);
  }

  remove(clientId: string): void {
    this.clients.delete(clientId);
  }

  update(clientId: string, eventTypes: EventType[]): void {
    const client = this.clients.get(clientId);
    if (!client) {
      return;
    }
    client.subscriptions = new Set(eventTypes);
  }

  matching(event: MissionEvent): ClientSession[] {
    return [...this.clients.values()].filter((client) => client.subscriptions.has(event.type));
  }

  all(): ClientSession[] {
    return [...this.clients.values()];
  }

  count(): number {
    return this.clients.size;
  }
}
