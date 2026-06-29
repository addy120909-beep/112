import { MarketTickPayload } from "@mission-control/core";

export interface MarketFeed {
  start(onTick: (tick: MarketTickPayload) => void): void;
  stop(): void;
}
