from __future__ import annotations

import argparse
import math
import sys
import time
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from trading_system.backtest.data import normalize_ohlcv
from trading_system.backtest.engine import BacktestConfig, BacktestEngine
from trading_system.backtest.models import Position, Signal
from trading_system.backtest.strategy import (
    DonchianBreakoutParams,
    DonchianBreakoutStrategy,
    Strategy,
)


BAR = "4h"
BAR_HOURS = 4
BARS_PER_YEAR = int(365 * 24 / BAR_HOURS)
SYMBOLS = ["BTC/USDT:USDT", "ETH/USDT:USDT"]
START = datetime(2021, 6, 26, tzinfo=UTC)
END = datetime(2026, 6, 26, tzinfo=UTC)


@dataclass(frozen=True)
class Scenario:
    name: str
    fee_multiplier: float = 1.0
    slippage_multiplier: float = 1.0
    extra_slippage_bps: float = 0.0
    fail_exit_signals: int = 0
    extreme_volatility: bool = False


class ExitSignalFailureStrategy(Strategy):
    def __init__(self, inner: Strategy, failures: int) -> None:
        self.inner = inner
        self.failures_left = failures
        self.warmup_bars = inner.warmup_bars

    def prepare_data(self, candles: pd.DataFrame) -> pd.DataFrame:
        return self.inner.prepare_data(candles)

    def on_bar(
        self,
        data: pd.DataFrame,
        index: int,
        position: Position | None,
    ) -> Signal:
        signal = self.inner.on_bar(data, index, position)
        if position is not None and signal.action == "exit" and self.failures_left > 0:
            self.failures_left -= 1
            return Signal(action="hold", reason="simulated_exit_signal_failure")
        return signal


def fetch_ohlcv(symbol: str, cache_dir: Path, refresh: bool) -> pd.DataFrame:
    cache_dir.mkdir(parents=True, exist_ok=True)
    cache_file = cache_dir / f"{symbol.replace('/', '_').replace(':', '_')}_{BAR}.csv"
    if cache_file.exists() and not refresh:
        return normalize_ohlcv(pd.read_csv(cache_file), symbol=symbol)

    try:
        import ccxt  # type: ignore
    except ImportError as exc:
        raise RuntimeError("ccxt is required to download OKX data.") from exc

    exchange = ccxt.okx(
        {
            "enableRateLimit": True,
            "options": {"defaultType": "swap"},
        }
    )
    exchange.load_markets()
    timeframe_ms = exchange.parse_timeframe(BAR) * 1000
    since = int(START.timestamp() * 1000)
    end_ms = int(END.timestamp() * 1000)
    rows: list[list[float]] = []

    while since < end_ms:
        batch = exchange.fetch_ohlcv(symbol, timeframe=BAR, since=since, limit=300)
        if not batch:
            break
        rows.extend(batch)
        next_since = int(batch[-1][0] + timeframe_ms)
        if next_since <= since:
            break
        since = next_since
        if batch[-1][0] >= end_ms:
            break
        time.sleep(exchange.rateLimit / 1000)

    candles = normalize_ohlcv(rows, symbol=symbol)
    candles = candles[(candles["datetime"] >= START) & (candles["datetime"] <= END)]
    candles.to_csv(cache_file, index=False)
    return candles.reset_index(drop=True)


def make_strategy(scenario: Scenario) -> Strategy:
    strategy: Strategy = DonchianBreakoutStrategy(
        DonchianBreakoutParams(
            entry_period=55,
            exit_period=20,
            trend_ema_period=200,
            atr_period=14,
            atr_stop_multiple=2.0,
            risk_fraction=0.01,
            leverage=15.0,
            volume_period=20,
            require_volume_filter=True,
        )
    )
    if scenario.fail_exit_signals > 0:
        strategy = ExitSignalFailureStrategy(strategy, scenario.fail_exit_signals)
    return strategy


def stress_candles(candles: pd.DataFrame, scenario: Scenario) -> pd.DataFrame:
    if not scenario.extreme_volatility:
        return candles
    data = candles.copy()
    center = (data["open"] + data["close"]) / 2
    high_distance = data["high"] - center
    low_distance = center - data["low"]
    data["high"] = center + high_distance * 2.5
    data["low"] = (center - low_distance * 2.5).clip(lower=0.01)
    shock_index = data["close"].pct_change().abs().nlargest(max(1, len(data) // 100)).index
    data.loc[shock_index, "high"] = data.loc[shock_index, "high"] * 1.03
    data.loc[shock_index, "low"] = data.loc[shock_index, "low"] * 0.97
    return data


def latency_slippage_bps(candles: pd.DataFrame, latency_seconds: float = 1.0) -> float:
    seconds_per_bar = BAR_HOURS * 3600
    range_bps = ((candles["high"] - candles["low"]) / candles["close"]).median() * 10_000
    return float(range_bps * math.sqrt(latency_seconds / seconds_per_bar))


def run_scenario(symbol: str, candles: pd.DataFrame, scenario: Scenario) -> dict[str, Any]:
    data = stress_candles(candles, scenario)
    extra_latency_slippage = scenario.extra_slippage_bps
    config = BacktestConfig(
        symbol=symbol,
        initial_equity=10_000.0,
        leverage=15.0,
        taker_fee_rate=0.0005 * scenario.fee_multiplier,
        slippage_bps=2.0 * scenario.slippage_multiplier + extra_latency_slippage,
        maintenance_margin_rate=0.005,
        risk_fraction=0.01,
        max_risk_fraction=0.02,
    )
    result = BacktestEngine(config=config, strategy=make_strategy(scenario)).run(data)
    return {
        "symbol": symbol,
        "scenario": scenario.name,
        "result": result,
        "metrics": build_metrics(result),
    }


def build_metrics(result: Any) -> dict[str, float]:
    equity = result.equity_curve.copy()
    equity["datetime"] = pd.to_datetime(equity["datetime"], utc=True)
    elapsed_days = max(
        (equity["datetime"].iloc[-1] - equity["datetime"].iloc[0]).total_seconds()
        / 86_400,
        1,
    )
    years = elapsed_days / 365
    total_return = result.final_equity / result.initial_equity - 1
    annual_return = (result.final_equity / result.initial_equity) ** (1 / years) - 1
    returns = equity["equity"].pct_change().dropna()
    annual_sharpe = 0.0
    if len(returns) and returns.std(ddof=0) > 0:
        annual_sharpe = float(returns.mean() / returns.std(ddof=0) * math.sqrt(BARS_PER_YEAR))

    trades = result.trades
    wins = [trade.net_pnl for trade in trades if trade.net_pnl > 0]
    losses = [trade.net_pnl for trade in trades if trade.net_pnl < 0]
    payoff_ratio = 0.0
    if wins and losses:
        payoff_ratio = (sum(wins) / len(wins)) / abs(sum(losses) / len(losses))
    elif wins:
        payoff_ratio = math.inf

    max_consecutive_losses = 0
    current_losses = 0
    for trade in trades:
        if trade.net_pnl < 0:
            current_losses += 1
            max_consecutive_losses = max(max_consecutive_losses, current_losses)
        else:
            current_losses = 0

    liquidations = sum(1 for trade in trades if trade.reason == "liquidation")
    liquidation_probability = liquidations / len(trades) if trades else 0.0

    return {
        "annual_return": annual_return,
        "total_return": total_return,
        "max_drawdown": result.metrics["max_drawdown"],
        "annual_sharpe": annual_sharpe,
        "win_rate": result.metrics["win_rate"],
        "payoff_ratio": payoff_ratio,
        "max_consecutive_losses": float(max_consecutive_losses),
        "liquidation_probability": liquidation_probability,
        "trade_count": result.metrics["trade_count"],
        "final_equity": result.final_equity,
    }


def run_regime_tests(symbol: str, candles: pd.DataFrame) -> list[dict[str, Any]]:
    regime_windows = {
        "bull_2023_2024": (
            pd.Timestamp("2023-10-01", tz="UTC"),
            pd.Timestamp("2024-03-31", tz="UTC"),
        ),
        "bear_2021_2022": (
            pd.Timestamp("2021-11-10", tz="UTC"),
            pd.Timestamp("2022-11-21", tz="UTC"),
        ),
        "range_2023": (
            pd.Timestamp("2023-03-01", tz="UTC"),
            pd.Timestamp("2023-09-30", tz="UTC"),
        ),
    }
    outputs = []
    for regime, (start, end) in regime_windows.items():
        segment = candles[(candles["datetime"] >= start) & (candles["datetime"] <= end)]
        if len(segment) < 260:
            continue
        scenario = Scenario(name=f"regime_{regime}")
        outputs.append(run_scenario(symbol, segment.reset_index(drop=True), scenario))
    return outputs


def format_pct(value: float) -> str:
    if math.isinf(value):
        return "inf"
    return f"{value * 100:.2f}%"


def format_number(value: float) -> str:
    if math.isinf(value):
        return "inf"
    return f"{value:.2f}"


def render_report(
    scenario_results: list[dict[str, Any]],
    regime_results: list[dict[str, Any]],
    data_ranges: dict[str, tuple[pd.Timestamp, pd.Timestamp, int]],
) -> str:
    generated = datetime.now(tz=UTC).strftime("%Y-%m-%d %H:%M:%S UTC")
    lines = [
        "# Donchian Trend Strategy Stress Test",
        "",
        f"Generated: {generated}",
        "",
        "## Data",
        "",
        "| Symbol | Start | End | 4H Bars |",
        "|---|---:|---:|---:|",
    ]
    for symbol, (start, end, rows) in data_ranges.items():
        lines.append(f"| {symbol} | {start} | {end} | {rows} |")

    lines.extend(
        [
            "",
            "## Stress Scenarios",
            "",
            "| Symbol | Scenario | Ann.Return | Max DD | Sharpe | Win Rate | Payoff | Max Loss Streak | Liq. Prob | Trades | Final Equity |",
            "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|",
        ]
    )
    for item in scenario_results:
        m = item["metrics"]
        lines.append(
            "| "
            f"{item['symbol']} | {item['scenario']} | {format_pct(m['annual_return'])} | "
            f"{format_pct(m['max_drawdown'])} | {format_number(m['annual_sharpe'])} | "
            f"{format_pct(m['win_rate'])} | {format_number(m['payoff_ratio'])} | "
            f"{int(m['max_consecutive_losses'])} | {format_pct(m['liquidation_probability'])} | "
            f"{int(m['trade_count'])} | {m['final_equity']:.2f} |"
        )

    lines.extend(
        [
            "",
            "## Regime Tests",
            "",
            "| Symbol | Regime | Ann.Return | Max DD | Sharpe | Win Rate | Payoff | Max Loss Streak | Liq. Prob | Trades |",
            "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|",
        ]
    )
    for item in regime_results:
        m = item["metrics"]
        regime = item["scenario"].replace("regime_", "")
        lines.append(
            "| "
            f"{item['symbol']} | {regime} | {format_pct(m['annual_return'])} | "
            f"{format_pct(m['max_drawdown'])} | {format_number(m['annual_sharpe'])} | "
            f"{format_pct(m['win_rate'])} | {format_number(m['payoff_ratio'])} | "
            f"{int(m['max_consecutive_losses'])} | {format_pct(m['liquidation_probability'])} | "
            f"{int(m['trade_count'])} |"
        )

    worst_dd = max(item["metrics"]["max_drawdown"] for item in scenario_results)
    worst_liq = max(item["metrics"]["liquidation_probability"] for item in scenario_results)
    avg_sharpe = sum(item["metrics"]["annual_sharpe"] for item in scenario_results) / len(
        scenario_results
    )
    suitability = "不适合高杠杆裸跑"
    if worst_dd < 0.3 and worst_liq == 0 and avg_sharpe > 0.5:
        suitability = "可小仓位高杠杆试运行"

    lines.extend(
        [
            "",
            "## Assessment",
            "",
            f"- Worst stress max drawdown: {format_pct(worst_dd)}",
            f"- Worst historical liquidation probability: {format_pct(worst_liq)}",
            f"- Average stress Sharpe: {format_number(avg_sharpe)}",
            f"- High leverage suitability: **{suitability}**",
            "",
            "Liquidation probability is historical scenario frequency, calculated as liquidation exits divided by total trades. It is not a forward probability model.",
        ]
    )
    return "\n".join(lines) + "\n"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--refresh", action="store_true")
    args = parser.parse_args()

    data_dir = ROOT / "data" / "okx"
    report_dir = ROOT / "reports" / "stress_test"
    report_dir.mkdir(parents=True, exist_ok=True)

    candles_by_symbol: dict[str, pd.DataFrame] = {}
    data_ranges: dict[str, tuple[pd.Timestamp, pd.Timestamp, int]] = {}
    for symbol in SYMBOLS:
        candles = fetch_ohlcv(symbol, data_dir, refresh=args.refresh)
        candles_by_symbol[symbol] = candles
        data_ranges[symbol] = (
            candles["datetime"].iloc[0],
            candles["datetime"].iloc[-1],
            len(candles),
        )
        print(f"Loaded {symbol}: {len(candles)} bars")

    scenario_results: list[dict[str, Any]] = []
    regime_results: list[dict[str, Any]] = []
    for symbol, candles in candles_by_symbol.items():
        latency_bps = latency_slippage_bps(candles, latency_seconds=1.0)
        scenarios = [
            Scenario("baseline"),
            Scenario("fee_plus_50pct", fee_multiplier=1.5),
            Scenario("slippage_3x", slippage_multiplier=3.0),
            Scenario("network_latency_1s", extra_slippage_bps=latency_bps),
            Scenario("three_exit_signal_failures", fail_exit_signals=3),
            Scenario(
                "extreme_volatility",
                fee_multiplier=1.5,
                slippage_multiplier=5.0,
                extreme_volatility=True,
            ),
        ]
        for scenario in scenarios:
            print(f"Running {symbol} / {scenario.name}")
            scenario_results.append(run_scenario(symbol, candles, scenario))
        regime_results.extend(run_regime_tests(symbol, candles))

    report = render_report(scenario_results, regime_results, data_ranges)
    report_path = report_dir / "donchian_stress_test.md"
    report_path.write_text(report, encoding="utf-8")
    print(f"Report written to {report_path}")
    print(report)


if __name__ == "__main__":
    main()
