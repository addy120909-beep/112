import { LearningUpdatePayload, MarketTickPayload, PerceptionPayload } from "@mission-control/core";

export class PerceptionEngine {
  interpret(tick: MarketTickPayload, memoryInfluence?: LearningUpdatePayload["memoryInfluence"]): PerceptionPayload {
    const perceptionWeightDelta = memoryInfluence?.perceptionWeightDelta ?? 0;
    const highVolatility = tick.volatility >= 0.018;
    const thinLiquidity = tick.volumeRatio < 0.75 || tick.spreadBps > 8;
    const trendDirection = this.trendDirection(tick);
    const signalQuality = clamp(0.7 - tick.volatility * 12 + tick.volumeRatio * 0.12 - tick.spreadBps * 0.02 + perceptionWeightDelta);
    const confidence = clamp(0.35 + signalQuality * 0.55 - (thinLiquidity ? 0.15 : 0) + perceptionWeightDelta * 0.5);
    const riskSignals = [
      thinLiquidity ? "liquidity_thin" : "",
      highVolatility ? "volatility_high" : "",
      signalQuality < 0.45 ? "signal_quality_low" : ""
    ].filter(Boolean);

    return {
      symbol: tick.symbol,
      regimeType: this.regimeType(highVolatility, thinLiquidity, signalQuality, trendDirection),
      trendDirection,
      signalQuality,
      confidence,
      riskSignals,
      observations: [
        `mark price ${tick.markPrice}`,
        `volume ratio ${tick.volumeRatio}`,
        `spread ${tick.spreadBps} bps`,
        `volatility ${tick.volatility}`,
        `shadow memory influence ${perceptionWeightDelta.toFixed(4)}`
      ]
    };
  }

  private trendDirection(tick: MarketTickPayload): PerceptionPayload["trendDirection"] {
    if (tick.price > tick.markPrice + 1) {
      return "down";
    }
    if (tick.price < tick.markPrice - 1) {
      return "up";
    }
    return "flat";
  }

  private regimeType(
    highVolatility: boolean,
    thinLiquidity: boolean,
    signalQuality: number,
    trendDirection: PerceptionPayload["trendDirection"]
  ): PerceptionPayload["regimeType"] {
    if (thinLiquidity) {
      return "liquidity_thin";
    }
    if (highVolatility && trendDirection !== "flat") {
      return "breakout_preparation";
    }
    if (highVolatility) {
      return "noise_dominated";
    }
    if (signalQuality >= 0.62) {
      return "mean_reversion_favorable";
    }
    return "transition_zone";
  }
}

function clamp(value: number): number {
  return Math.max(0, Math.min(1, Number(value.toFixed(4))));
}
