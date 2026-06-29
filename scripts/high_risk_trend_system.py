from __future__ import annotations

import math
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from trading_system.backtest.data import normalize_ohlcv
from trading_system.backtest.engine import BacktestConfig, BacktestEngine
from trading_system.backtest.indicators import atr, donchian_high, donchian_low, ema
from trading_system.backtest.metrics import max_drawdown
from trading_system.backtest.models import BacktestResult, Position, Signal
from trading_system.backtest.strategy import Strategy


BARS_PER_YEAR = int(365 * 24 / 4)
SYMBOL_FILES = {
    "BTC/USDT:USDT": ROOT / "data" / "okx" / "BTC_USDT_USDT_4h.csv",
    "ETH/USDT:USDT": ROOT / "data" / "okx" / "ETH_USDT_USDT_4h.csv",
}


@dataclass(frozen=True)
class HighRiskTrendParams:
    entry_period: int = 90
    exit_period: int = 45
    ema_fast: int = 50
    ema_slow: int = 200
    adx_period: int = 14
    adx_min: float = 32.0
    atr_period: int = 14
    min_atr_pct: float = 0.010
    max_atr_pct: float = 0.035
    volume_period: int = 30
    volume_multiplier: float = 1.35
    risk_fraction: float = 0.018
    stop_atr_multiple: float = 1.00
    min_stop_pct: float = 0.009
    max_stop_pct: float = 0.025
    reward_risk: float = 6.5
    min_leverage: float = 20.0
    max_leverage: float = 80.0
    liquidation_safety_buffer: float = 0.006
    maintenance_margin_rate: float = 0.005


class HighConvictionTrendStrategy(Strategy):
    def __init__(self, params: HighRiskTrendParams | None = None) -> None:
        self.params = params or HighRiskTrendParams()
        self.warmup_bars = max(
            self.params.entry_period,
            self.params.exit_period,
            self.params.ema_slow,
            self.params.adx_period * 3,
            self.params.volume_period,
        ) + 5

    def prepare_data(self, candles: pd.DataFrame) -> pd.DataFrame:
        p = self.params
        data = candles.copy()
        data["ema_fast"] = ema(data["close"], p.ema_fast)
        data["ema_slow"] = ema(data["close"], p.ema_slow)
        data["atr"] = atr(data, p.atr_period)
        data["atr_pct"] = data["atr"] / data["close"]
        data["entry_high"] = donchian_high(data, p.entry_period).shift(1)
        data["entry_low"] = donchian_low(data, p.entry_period).shift(1)
        data["exit_high"] = donchian_high(data, p.exit_period).shift(1)
        data["exit_low"] = donchian_low(data, p.exit_period).shift(1)
        data["volume_ma"] = data["volume"].rolling(
            window=p.volume_period,
            min_periods=p.volume_period,
        ).mean()
        data["adx"] = calculate_adx(data, p.adx_period)
        data["ema_gap"] = (data["ema_fast"] - data["ema_slow"]).abs() / data["close"]
        return data

    def on_bar(
        self,
        data: pd.DataFrame,
        index: int,
        position: Position | None,
    ) -> Signal:
        row = data.iloc[index]
        p = self.params
        if any(
            pd.isna(row[column])
            for column in ["atr", "atr_pct", "adx", "entry_high", "entry_low"]
        ):
            return Signal()

        close = float(row["close"])
        atr_pct = float(row["atr_pct"])

        if position is not None:
            if position.side == "long" and close < float(row["exit_low"]):
                return Signal(action="exit", reason="donchian_exit_long")
            if position.side == "short" and close > float(row["exit_high"]):
                return Signal(action="exit", reason="donchian_exit_short")
            return Signal()

        is_tradeable_trend = (
            float(row["adx"]) >= p.adx_min
            and p.min_atr_pct <= atr_pct <= p.max_atr_pct
            and float(row["volume"]) >= float(row["volume_ma"]) * p.volume_multiplier
            and float(row["ema_gap"]) >= 0.015
        )
        if not is_tradeable_trend:
            return Signal()

        stop_pct = min(
            max(atr_pct * p.stop_atr_multiple, p.min_stop_pct),
            p.max_stop_pct,
        )
        leverage = self._dynamic_leverage(stop_pct)
        if leverage < p.min_leverage:
            return Signal()

        if close > float(row["entry_high"]) and close > float(row["ema_fast"]) > float(
            row["ema_slow"]
        ):
            stop_loss = close * (1.0 - stop_pct)
            take_profit = close * (1.0 + stop_pct * p.reward_risk)
            return Signal(
                action="enter_long",
                reason="high_conviction_long",
                stop_loss=stop_loss,
                take_profit=take_profit,
                risk_fraction=p.risk_fraction,
                leverage=leverage,
                metadata={"stop_pct": stop_pct, "reward_risk": p.reward_risk},
            )

        if close < float(row["entry_low"]) and close < float(row["ema_fast"]) < float(
            row["ema_slow"]
        ):
            stop_loss = close * (1.0 + stop_pct)
            take_profit = close * (1.0 - stop_pct * p.reward_risk)
            return Signal(
                action="enter_short",
                reason="high_conviction_short",
                stop_loss=stop_loss,
                take_profit=take_profit,
                risk_fraction=p.risk_fraction,
                leverage=leverage,
                metadata={"stop_pct": stop_pct, "reward_risk": p.reward_risk},
            )

        return Signal()

    def _dynamic_leverage(self, stop_pct: float) -> float:
        p = self.params
        max_safe_leverage = 1.0 / (
            stop_pct + p.maintenance_margin_rate + p.liquidation_safety_buffer
        )
        return max(p.min_leverage, min(p.max_leverage, math.floor(max_safe_leverage)))


def calculate_adx(data: pd.DataFrame, period: int) -> pd.Series:
    high = data["high"]
    low = data["low"]
    close = data["close"]
    up_move = high.diff()
    down_move = -low.diff()
    plus_dm = up_move.where((up_move > down_move) & (up_move > 0), 0.0)
    minus_dm = down_move.where((down_move > up_move) & (down_move > 0), 0.0)

    true_range = pd.concat(
        [
            high - low,
            (high - close.shift(1)).abs(),
            (low - close.shift(1)).abs(),
        ],
        axis=1,
    ).max(axis=1)

    atr_smoothed = true_range.ewm(alpha=1 / period, adjust=False).mean()
    plus_di = 100 * plus_dm.ewm(alpha=1 / period, adjust=False).mean() / atr_smoothed
    minus_di = 100 * minus_dm.ewm(alpha=1 / period, adjust=False).mean() / atr_smoothed
    dx = 100 * (plus_di - minus_di).abs() / (plus_di + minus_di)
    return dx.ewm(alpha=1 / period, adjust=False).mean()


def run_symbol(symbol: str, initial_equity: float) -> BacktestResult:
    candles = normalize_ohlcv(pd.read_csv(SYMBOL_FILES[symbol]), symbol=symbol)
    params = HighRiskTrendParams()
    strategy = HighConvictionTrendStrategy(params)
    config = BacktestConfig(
        symbol=symbol,
        initial_equity=initial_equity,
        leverage=params.max_leverage,
        taker_fee_rate=0.0005,
        slippage_bps=3.0,
        maintenance_margin_rate=params.maintenance_margin_rate,
        risk_fraction=params.risk_fraction,
        max_risk_fraction=0.04,
        max_margin_fraction=0.92,
        liquidation_first_ordering=False,
    )
    return BacktestEngine(config=config, strategy=strategy).run(
        candles,
        parameters=params.__dict__,
    )


def combine_equity(results: list[BacktestResult]) -> pd.DataFrame:
    frames = []
    for result in results:
        frame = result.equity_curve[["datetime", "equity"]].copy()
        frame["datetime"] = pd.to_datetime(frame["datetime"], utc=True)
        frame = frame.rename(columns={"equity": result.symbol})
        frames.append(frame)

    combined = frames[0]
    for frame in frames[1:]:
        combined = pd.merge_asof(
            combined.sort_values("datetime"),
            frame.sort_values("datetime"),
            on="datetime",
            direction="nearest",
            tolerance=pd.Timedelta("4h"),
        )
    symbol_columns = [result.symbol for result in results]
    combined[symbol_columns] = combined[symbol_columns].ffill().bfill()
    combined["equity"] = combined[symbol_columns].sum(axis=1)
    combined["drawdown"] = combined["equity"] / combined["equity"].cummax() - 1.0
    return combined


def performance_metrics(equity: pd.DataFrame, initial_equity: float) -> dict[str, float]:
    years = max(
        (equity["datetime"].iloc[-1] - equity["datetime"].iloc[0]).total_seconds()
        / (365 * 24 * 3600),
        1e-9,
    )
    final_equity = float(equity["equity"].iloc[-1])
    returns = equity["equity"].pct_change().dropna()
    sharpe = 0.0
    if len(returns) and returns.std(ddof=0) > 0:
        sharpe = float(returns.mean() / returns.std(ddof=0) * math.sqrt(BARS_PER_YEAR))
    return {
        "initial_equity": initial_equity,
        "final_equity": final_equity,
        "total_return": final_equity / initial_equity - 1.0,
        "annual_return": (final_equity / initial_equity) ** (1.0 / years) - 1.0,
        "max_drawdown": max_drawdown(equity["equity"]),
        "sharpe": sharpe,
    }


def trade_metrics(results: list[BacktestResult]) -> dict[str, float]:
    trades = [trade for result in results for trade in result.trades]
    wins = [trade.net_pnl for trade in trades if trade.net_pnl > 0]
    losses = [trade.net_pnl for trade in trades if trade.net_pnl < 0]
    liquidations = [trade for trade in trades if trade.reason == "liquidation"]
    payoff = 0.0
    if wins and losses:
        payoff = (sum(wins) / len(wins)) / abs(sum(losses) / len(losses))
    elif wins:
        payoff = math.inf

    max_loss_streak = 0
    current = 0
    for trade in sorted(trades, key=lambda item: item.exit_time):
        if trade.net_pnl < 0:
            current += 1
            max_loss_streak = max(max_loss_streak, current)
        else:
            current = 0

    return {
        "trade_count": float(len(trades)),
        "win_rate": len(wins) / len(trades) if trades else 0.0,
        "payoff_ratio": payoff,
        "max_loss_streak": float(max_loss_streak),
        "liquidation_count": float(len(liquidations)),
        "liquidation_probability_per_trade": len(liquidations) / len(trades)
        if trades
        else 0.0,
    }


def liquidation_buffer_analysis(results: list[BacktestResult]) -> pd.DataFrame:
    rows = []
    for result in results:
        for trade in result.trades:
            if trade.side == "long":
                liq = trade.entry_price * (1 - 1 / trade.leverage + 0.005)
                adverse = (trade.entry_price - liq) / trade.entry_price
            else:
                liq = trade.entry_price * (1 + 1 / trade.leverage - 0.005)
                adverse = (liq - trade.entry_price) / trade.entry_price
            rows.append(
                {
                    "symbol": trade.symbol,
                    "side": trade.side,
                    "leverage": trade.leverage,
                    "entry_time": trade.entry_time,
                    "exit_time": trade.exit_time,
                    "reason": trade.reason,
                    "liq_adverse_pct": adverse,
                    "bars_held": trade.bars_held,
                    "net_pnl": trade.net_pnl,
                }
            )
    return pd.DataFrame(rows)


def render_equity_curve(equity: pd.DataFrame, output_path: Path) -> None:
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    plt.style.use("seaborn-v0_8-whitegrid")
    fig, (equity_ax, drawdown_ax) = plt.subplots(
        nrows=2,
        ncols=1,
        figsize=(14, 8),
        sharex=True,
        gridspec_kw={"height_ratios": [3, 1]},
    )
    equity_ax.plot(equity["datetime"], equity["equity"], color="#0f766e", linewidth=1.8)
    equity_ax.set_title("BTC + ETH High-Risk Trend System Equity Curve")
    equity_ax.set_ylabel("Equity USDT")
    drawdown_ax.fill_between(
        equity["datetime"],
        equity["drawdown"] * 100,
        0,
        color="#dc2626",
        alpha=0.25,
    )
    drawdown_ax.set_ylabel("Drawdown %")
    drawdown_ax.set_xlabel("Time UTC")
    fig.tight_layout()
    fig.savefig(output_path, dpi=150)
    plt.close(fig)


def pct(value: float) -> str:
    return f"{value * 100:.2f}%"


def num(value: float) -> str:
    if math.isinf(value):
        return "inf"
    return f"{value:.2f}"


def render_report(
    results: list[BacktestResult],
    equity: pd.DataFrame,
    portfolio_metrics: dict[str, float],
    trades: dict[str, float],
    liq_analysis: pd.DataFrame,
    report_path: Path,
    chart_path: Path,
    equity_csv_path: Path,
) -> None:
    symbol_rows = []
    for result in results:
        symbol_trades = trade_metrics([result])
        symbol_rows.append(
            "| "
            f"{result.symbol} | {pct(result.metrics['total_return'])} | "
            f"{pct(result.metrics['max_drawdown'])} | "
            f"{pct(symbol_trades['win_rate'])} | {num(symbol_trades['payoff_ratio'])} | "
            f"{int(symbol_trades['trade_count'])} | "
            f"{pct(symbol_trades['liquidation_probability_per_trade'])} |"
        )

    leverage_stats = "No trades"
    if not liq_analysis.empty:
        leverage_stats = (
            f"min={liq_analysis['leverage'].min():.0f}, "
            f"median={liq_analysis['leverage'].median():.0f}, "
            f"max={liq_analysis['leverage'].max():.0f}"
        )
    liq_quantiles = "No trades"
    if not liq_analysis.empty:
        q = liq_analysis["liq_adverse_pct"].quantile([0.1, 0.5, 0.9])
        liq_quantiles = (
            f"10%={pct(float(q.loc[0.1]))}, "
            f"median={pct(float(q.loc[0.5]))}, "
            f"90%={pct(float(q.loc[0.9]))}"
        )

    content = "\n".join(
        [
            "# High-Risk BTC/ETH Trend Capture System",
            "",
            "This is a research backtest, not investment advice. Results use cached OKX 4H candles.",
            "",
            "## Strategy Rules",
            "",
            "- Universe: BTC/USDT perpetual and ETH/USDT perpetual only.",
            "- Timeframe: 4H.",
            "- Market filter: trade only when EMA50/EMA200 trend alignment, ADX, volume expansion, ATR regime, and Donchian breakout agree.",
            "- Non-trend regime: hold cash.",
            "- Leverage: dynamic 20x to 80x; liquidation safety formula can reduce actual leverage below 80x.",
            "- Stop: ATR-based protective stop, clipped to 0.9%-2.5%.",
            "- Take profit: fixed 6.5R target, so designed reward/risk is greater than 1:5.",
            "- Risk: 1.8% equity risk per trade before margin and liquidation constraints.",
            "",
            "## Portfolio Results",
            "",
            f"- Initial equity: {portfolio_metrics['initial_equity']:.2f}",
            f"- Final equity: {portfolio_metrics['final_equity']:.2f}",
            f"- Total return: {pct(portfolio_metrics['total_return'])}",
            f"- Annual return: {pct(portfolio_metrics['annual_return'])}",
            f"- Max drawdown: {pct(portfolio_metrics['max_drawdown'])}",
            f"- Sharpe: {num(portfolio_metrics['sharpe'])}",
            f"- Win rate: {pct(trades['win_rate'])}",
            f"- Realized payoff ratio: {num(trades['payoff_ratio'])}",
            f"- Max consecutive losses: {int(trades['max_loss_streak'])}",
            f"- Trades: {int(trades['trade_count'])}",
            f"- Liquidation exits: {int(trades['liquidation_count'])}",
            f"- Historical liquidation probability per trade: {pct(trades['liquidation_probability_per_trade'])}",
            "",
            f"Equity curve: `{chart_path}`",
            f"Equity CSV: `{equity_csv_path}`",
            "",
            "## Symbol Breakdown",
            "",
            "| Symbol | Total Return | Max DD | Win Rate | Payoff | Trades | Liq. Prob |",
            "|---|---:|---:|---:|---:|---:|---:|",
            *symbol_rows,
            "",
            "## Liquidation Probability Analysis",
            "",
            f"- Leverage distribution: {leverage_stats}",
            f"- Liquidation adverse move buffer from entry: {liq_quantiles}",
            "- Probability definition: historical liquidation exits divided by historical trades in this backtest.",
            "- Caveat: 4H OHLC data cannot prove whether a protective stop or liquidation price traded first inside a candle; this study assumes exchange stop protection can execute before liquidation when the stop is above the liquidation threshold.",
            "",
            "## CTO Assessment",
            "",
            assessment(portfolio_metrics, trades),
            "",
        ]
    )
    report_path.write_text(content, encoding="utf-8")


def assessment(portfolio: dict[str, float], trades: dict[str, float]) -> str:
    if trades["liquidation_probability_per_trade"] > 0.05:
        return (
            "Not suitable for unattended 20x-80x live operation yet. The return profile is "
            "aggressive, but liquidation frequency is too high for production."
        )
    if portfolio["max_drawdown"] > 0.50:
        return (
            "Not suitable under the 50% drawdown target. Trend filter needs to become stricter "
            "or per-trade risk must be reduced."
        )
    if trades["payoff_ratio"] < 5:
        return (
            "The strategy design targets above 1:5, but realized payoff is below 5. It needs "
            "better exit logic before production."
        )
    return (
        "Research result is viable for simulated high-risk testing. Production still requires "
        "live slippage, kill-switch, and exchange liquidation guard validation."
    )


def main() -> None:
    report_dir = ROOT / "reports" / "high_risk_trend"
    report_dir.mkdir(parents=True, exist_ok=True)
    results = [run_symbol(symbol, initial_equity=5_000.0) for symbol in SYMBOL_FILES]
    equity = combine_equity(results)
    equity_csv_path = report_dir / "equity_curve.csv"
    chart_path = report_dir / "equity_curve.png"
    report_path = report_dir / "high_risk_trend_report.md"
    liq_csv_path = report_dir / "liquidation_analysis.csv"

    equity.to_csv(equity_csv_path, index=False)
    render_equity_curve(equity, chart_path)
    liq_analysis = liquidation_buffer_analysis(results)
    liq_analysis.to_csv(liq_csv_path, index=False)
    portfolio = performance_metrics(equity, initial_equity=10_000.0)
    trades = trade_metrics(results)
    render_report(
        results=results,
        equity=equity,
        portfolio_metrics=portfolio,
        trades=trades,
        liq_analysis=liq_analysis,
        report_path=report_path,
        chart_path=chart_path,
        equity_csv_path=equity_csv_path,
    )
    print(report_path)
    print(chart_path)
    print(equity_csv_path)
    print(liq_csv_path)
    print(f"final_equity={portfolio['final_equity']:.2f}")
    print(f"max_drawdown={portfolio['max_drawdown']:.4f}")
    print(f"liquidation_probability={trades['liquidation_probability_per_trade']:.4f}")


if __name__ == "__main__":
    main()
