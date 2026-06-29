import type { MissionEvent } from "@mission-control/core";

export class EventReplayBuffer {
  private readonly events: MissionEvent[] = [];

  constructor(private readonly limit: number) {}

  push(event: MissionEvent): void {
    this.events.push(event);
    if (this.events.length > this.limit) {
      this.events.shift();
    }
  }

  last(limit = this.limit): MissionEvent[] {
    return this.events.slice(Math.max(0, this.events.length - limit));
  }
}
