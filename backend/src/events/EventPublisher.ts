import { MissionEvent, validateEvent } from "@mission-control/core";

export class EventPublisher {
  private readonly queue: MissionEvent[] = [];
  private flushing = false;
  private retryTimer?: NodeJS.Timeout;

  constructor(
    private readonly gatewayUrl: string,
    private readonly maxQueueSize = 2000
  ) {}

  async publish(event: MissionEvent): Promise<void> {
    const validation = validateEvent(event);
    if (!validation.ok) {
      throw new Error(`Refusing to publish invalid event: ${validation.error}`);
    }
    this.queue.push(event);
    if (this.queue.length > this.maxQueueSize) {
      this.queue.shift();
      console.error("Event publisher queue overflow; dropped oldest event.");
    }
    await this.flush();
  }

  private async flush(): Promise<void> {
    if (this.flushing) {
      return;
    }
    this.flushing = true;
    try {
      while (this.queue.length > 0) {
        const event = this.queue[0];
        const response = await fetch(this.gatewayUrl, {
          method: "POST",
          headers: {
            "content-type": "application/json"
          },
          body: JSON.stringify(event)
        });

        if (!response.ok) {
          const body = await response.text().catch(() => "");
          throw new Error(`Gateway rejected event ${event.type}: ${response.status} ${body}`);
        }
        this.queue.shift();
      }
    } catch (error) {
      const message = error instanceof Error ? error.message : "unknown_publish_error";
      console.error(`Event publish failed; retrying. ${message}`);
      this.scheduleRetry();
    } finally {
      this.flushing = false;
    }
  }

  private scheduleRetry(): void {
    if (this.retryTimer) {
      return;
    }
    this.retryTimer = setTimeout(() => {
      this.retryTimer = undefined;
      void this.flush();
    }, 1000);
  }
}
