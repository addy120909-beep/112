export interface BackendConfig {
  gatewayUrl: string;
  tickIntervalMs: number;
  symbol: string;
}

export function loadConfig(): BackendConfig {
  return {
    gatewayUrl: process.env.GATEWAY_URL ?? "http://localhost:8787/events",
    tickIntervalMs: Number(process.env.TICK_INTERVAL_MS ?? 1000),
    symbol: process.env.MARKET_SYMBOL ?? "BTC-USDT-SWAP"
  };
}
