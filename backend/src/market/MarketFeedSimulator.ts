import { MarketTickPayload } from "@mission-control/core";
import { MarketFeed } from "./MarketFeed";

export class MarketFeedSimulator implements MarketFeed {
  private timer?: NodeJS.Timeout;
  private price = 60385.4;
  private tick = 0;

  constructor(
    private readonly symbol: string,
    private readonly intervalMs: number
  ) {}

  start(onTick: (tick: MarketTickPayload) => void): void {
    this.stop();
    this.timer = setInterval(() => {
      this.tick += 1;
      const wave = Math.sin(this.tick / 12);
      const drift = Math.cos(this.tick / 31) * 7;
      this.price = Math.max(1000, this.price + wave * 14 + drift);
      const volumeRatio = 0.6 + Math.abs(Math.sin(this.tick / 8)) * 1.2;
      const volatility = 0.004 + Math.abs(Math.sin(this.tick / 18)) * 0.018;
      onTick({
        symbol: this.symbol,
        price: round(this.price),
        markPrice: round(this.price + Math.sin(this.tick / 6) * 3),
        volume: round(1000 + volumeRatio * 500),
        volumeRatio: round(volumeRatio, 4),
        spreadBps: round(2 + Math.abs(Math.cos(this.tick / 9)) * 8, 4),
        volatility: round(volatility, 6),
        timestamp: new Date().toISOString()
      });
    }, this.intervalMs);
  }

  stop(): void {
    if (this.timer) {
      clearInterval(this.timer);
      this.timer = undefined;
    }
  }
}

function round(value: number, decimals = 2): number {
  const factor = 10 ** decimals;
  return Math.round(value * factor) / factor;
}
