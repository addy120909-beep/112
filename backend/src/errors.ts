import { MissionEvent, createEvent } from "@mission-control/core";

export async function withEngineBoundary<T>(
  source: string,
  publish: (event: MissionEvent) => Promise<void>,
  fn: () => Promise<T> | T
): Promise<T | undefined> {
  try {
    return await fn();
  } catch (error) {
    const message = error instanceof Error ? error.message : "Unknown engine error";
    try {
      await publish(
        createEvent("SYSTEM_ERROR", "system", {
          message: `${source}:${message}`,
          recoverable: true
        }) as MissionEvent
      );
    } catch (publishError) {
      const publishMessage = publishError instanceof Error ? publishError.message : "unknown_publish_error";
      console.error(`Engine boundary could not publish SYSTEM_ERROR: ${source}:${message}; publish=${publishMessage}`);
    }
    return undefined;
  }
}
