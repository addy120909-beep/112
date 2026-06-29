import { MissionEvent, createEvent } from "./events";
import { validateEvent } from "./validation";

export type EventHandler = (event: MissionEvent) => void;

export class EventBus {
  private readonly handlers = new Set<EventHandler>();
  private readonly replayBuffer: MissionEvent[] = [];

  constructor(private readonly maxReplayEvents = 500) {}

  publish(event: MissionEvent): MissionEvent {
    const validation = validateEvent(event);
    if (!validation.ok) {
      const errorEvent = createEvent("UNKNOWN_EVENT", "system", {
        message: validation.error ?? "invalid_event",
        recoverable: true,
        originalType: typeof (event as { type?: unknown })?.type === "string" ? (event as { type: string }).type : undefined
      }) as MissionEvent;
      this.storeAndEmit(errorEvent);
      return errorEvent;
    }
    this.storeAndEmit(event);
    return event;
  }

  subscribe(handler: EventHandler): () => void {
    this.handlers.add(handler);
    return () => this.handlers.delete(handler);
  }

  replay(limit = this.maxReplayEvents): MissionEvent[] {
    return this.replayBuffer.slice(Math.max(0, this.replayBuffer.length - limit));
  }

  private storeAndEmit(event: MissionEvent): void {
    this.replayBuffer.push(event);
    if (this.replayBuffer.length > this.maxReplayEvents) {
      this.replayBuffer.shift();
    }
    for (const handler of this.handlers) {
      handler(event);
    }
  }
}
