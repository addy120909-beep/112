from __future__ import annotations

import argparse
import csv
import json
import math
import statistics
import sys
import time
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from trading_system.execution.okx_client import OKXClient, OKXClientConfig, load_dotenv


BTC = "BTC-USDT-SWAP"
ETH = "ETH-USDT-SWAP"


@dataclass(frozen=True)
class Bar:
    ts: int
    open: float
    high: float
    low: float
    close: float
    volume: float


@dataclass
class SimPosition:
    mode: str
    opened_ts: int
    legs: list[dict[str, float | str]]
    z_score: float
    entry_equity: float


def parse_time(value: str) -> int:
    return int(datetime.fromisoformat(value.replace("Z", "+00:00")).timestamp() * 1000)


def iso_ms(ts: int) -> str:
    return datetime.fromtimestamp(ts / 1000, UTC).isoformat(timespec="minutes")


def fetch_history(
    client: OKXClient,
    inst_id: str,
    start_ms: int,
    end_ms: int,
    cache_path: Path,
    max_pages: int | None,
    sleep_seconds: float,
) -> list[Bar]:
    cache_path.parent.mkdir(parents=True, exist_ok=True)
    existing = load_cache(cache_path)
    existing_ts = {bar.ts for bar in existing}
    cursor = min((bar.ts for bar in existing), default=end_ms + 60_000)
    pages = 0
    while cursor > start_ms:
        response = client.get_history_candles(inst_id=inst_id, bar="1m", limit=100, after=str(cursor))
        rows = response.get("data") or []
        if not rows:
            break
        new_rows: list[Bar] = []
        for row in rows:
            ts = int(row[0])
            if ts < start_ms or ts > end_ms or ts in existing_ts:
                continue
            new_rows.append(
                Bar(
                    ts=ts,
                    open=float(row[1]),
                    high=float(row[2]),
                    low=float(row[3]),
                    close=float(row[4]),
                    volume=float(row[5]),
                )
            )
            existing_ts.add(ts)
        if new_rows:
            append_cache(cache_path, new_rows)
            existing.extend(new_rows)
        cursor = min(int(row[0]) for row in rows)
        pages += 1
        if max_pages is not None and pages >= max_pages:
            break
        time.sleep(sleep_seconds)
    return sorted([bar for bar in existing if start_ms <= bar.ts <= end_ms], key=lambda bar: bar.ts)


def load_cache(path: Path) -> list[Bar]:
    if not path.exists():
        return []
    bars: list[Bar] = []
    with path.open("r", encoding="utf-8", newline="") as file:
        for row in csv.DictReader(file):
            bars.append(
                Bar(
                    ts=int(row["ts"]),
                    open=float(row["open"]),
                    high=float(row["high"]),
                    low=float(row["low"]),
                    close=float(row["close"]),
                    volume=float(row["volume"]),
                )
            )
    return bars


def append_cache(path: Path, rows: list[Bar]) -> None:
    write_header = not path.exists()
    with path.open("a", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=["ts", "open", "high", "low", "close", "volume"])
        if write_header:
            writer.writeheader()
        for row in rows:
            writer.writerow(row.__dict__)


def hourly_closes(bars: list[Bar]) -> dict[int, float]:
    result: dict[int, float] = {}
    for bar in bars:
        bucket = bar.ts - (bar.ts % 3_600_000)
        result[bucket] = bar.close
    return result


def ema(values: list[float], period: int) -> float:
    if not values:
        return 0.0
    alpha = 2 / (period + 1)
    current = values[0]
    for value in values[1:]:
        current = alpha * value + (1 - alpha) * current
    return current


def atr_from_hourly(values: list[float], period: int = 14) -> float:
    if len(values) <= period:
        return 0.0
    ranges = [abs(values[i] - values[i - 1]) for i in range(1, len(values))]
    return sum(ranges[-period:]) / period


def hedge_ratio(btc_values: list[float], eth_values: list[float]) -> float:
    length = min(len(btc_values), len(eth_values))
    x = eth_values[-length:]
    y = btc_values[-length:]
    x_mean = sum(x) / length
    y_mean = sum(y) / length
    var_x = sum((item - x_mean) ** 2 for item in x)
    cov = sum((xv - x_mean) * (yv - y_mean) for xv, yv in zip(x, y))
    beta = cov / var_x if var_x else 18.0
    return max(1.0, min(80.0, beta))


def z_score(btc_values: list[float], eth_values: list[float], beta: float) -> float:
    length = min(len(btc_values), len(eth_values), 160)
    spreads = [b - beta * e for b, e in zip(btc_values[-length:], eth_values[-length:])]
    if len(spreads) < 30:
        return 0.0
    mean = sum(spreads) / len(spreads)
    std = statistics.pstdev(spreads)
    return (spreads[-1] - mean) / std if std else 0.0


def adaptive_leverage(price: float, atr_value: float, min_leverage: int, max_leverage: int) -> int:
    atr_pct_percent = atr_value / price * 100 if price else 1.0
    return int(max(min_leverage, min(max_leverage, 50 / max(atr_pct_percent, 0.01))))


def run_backtest(args: argparse.Namespace, btc: list[Bar], eth: list[Bar]) -> dict[str, Any]:
    btc_by_ts = {bar.ts: bar for bar in btc}
    eth_by_ts = {bar.ts: bar for bar in eth}
    timestamps = sorted(set(btc_by_ts) & set(eth_by_ts))
    btc_hour = hourly_closes(btc)
    eth_hour = hourly_closes(eth)
    hourly_keys: list[int] = []
    equity = args.initial_equity
    peak = equity
    position: SimPosition | None = None
    trades: list[dict[str, Any]] = []
    equity_curve: list[tuple[int, float]] = []
    params = {"entry_z": 2.0, "exit_z": 0.5, "version": 1}
    evolution: list[dict[str, Any]] = []
    last_hour = -1
    current_beta = 18.0
    current_z = 0.0
    for ts in timestamps:
        btc_bar = btc_by_ts[ts]
        eth_bar = eth_by_ts[ts]
        hour = ts - (ts % 3_600_000)
        if hour != last_hour:
            last_hour = hour
            hourly_keys = [key for key in sorted(btc_hour) if key <= hour and key in eth_hour]
            btc_h = [btc_hour[key] for key in hourly_keys]
            eth_h = [eth_hour[key] for key in hourly_keys]
            if len(btc_h) >= 200:
                current_beta = hedge_ratio(btc_h[-200:], eth_h[-200:])
                current_z = z_score(btc_h, eth_h, current_beta)
        if ts % 86_400_000 == 0:
            recent = trades[-80:]
            closed = [trade for trade in recent if trade["net_pnl"] != 0]
            wins = [trade for trade in closed if trade["net_pnl"] > 0]
            profit = sum(trade["net_pnl"] for trade in closed)
            old = dict(params)
            if len(closed) >= 5 and profit < 0:
                params["entry_z"] = min(2.5, params["entry_z"] + 0.1)
                params["exit_z"] = min(0.8, params["exit_z"] + 0.05)
            elif len(closed) >= 5 and len(wins) / len(closed) >= 0.6:
                params["entry_z"] = max(1.5, params["entry_z"] - 0.05)
                params["exit_z"] = max(0.3, params["exit_z"] - 0.03)
            if params != old:
                params["version"] += 1
                evolution.append({"ts": iso_ms(ts), "old": old, "new": dict(params), "sample": len(closed)})
        unrealized = 0.0
        if position:
            unrealized = position_pnl(position, btc_bar.close, eth_bar.close, args)
            exit_reason = ""
            if position.mode == "stat_arb" and abs(current_z) <= params["exit_z"]:
                exit_reason = "z_score_mean_reversion"
            if not exit_reason and ts - position.opened_ts >= args.time_stop_seconds * 1000:
                exit_reason = "time_stop_30m"
            if not exit_reason and unrealized <= -position.entry_equity * args.risk_fraction:
                exit_reason = "portfolio_risk_stop"
            if not exit_reason and hard_stop(position, btc_bar.close, eth_bar.close, args.hard_stop_pct):
                exit_reason = "hard_stop_1_5pct"
            if exit_reason:
                close_cost = trading_cost(position_notional(position), args)
                net = unrealized - close_cost
                equity += net
                trades.append(
                    {
                        "opened": iso_ms(position.opened_ts),
                        "closed": iso_ms(ts),
                        "mode": position.mode,
                        "z_score": position.z_score,
                        "gross_pnl": unrealized,
                        "net_pnl": net,
                        "reason": exit_reason,
                    }
                )
                position = None
                unrealized = 0.0
        if position is None and len(hourly_keys) >= 200:
            btc_h = [btc_hour[key] for key in hourly_keys]
            eth_h = [eth_hour[key] for key in hourly_keys]
            if abs(current_z) >= params["entry_z"]:
                btc_side = "sell" if current_z > 0 else "buy"
                eth_side = "buy" if current_z > 0 else "sell"
                position = open_pair(args, ts, equity, btc_bar.close, eth_bar.close, btc_h, eth_h, current_z)
                position.legs[0]["side"] = btc_side
                position.legs[1]["side"] = eth_side
                equity -= trading_cost(position_notional(position), args)
            else:
                position = try_open_trend(args, ts, equity, btc_bar.close, eth_bar.close, btc_h, eth_h)
                if position:
                    equity -= trading_cost(position_notional(position), args)
        total_equity = equity + (position_pnl(position, btc_bar.close, eth_bar.close, args) if position else 0.0)
        peak = max(peak, total_equity)
        equity_curve.append((ts, total_equity))
    metrics = summarize(args.initial_equity, equity_curve, trades)
    return {"metrics": metrics, "trades": trades, "evolution": evolution, "bars": len(timestamps)}


def open_pair(args: argparse.Namespace, ts: int, equity: float, btc_price: float, eth_price: float, btc_h: list[float], eth_h: list[float], current_z: float) -> SimPosition:
    btc_atr = atr_from_hourly(btc_h)
    eth_atr = atr_from_hourly(eth_h)
    btc_leverage = adaptive_leverage(btc_price, btc_atr, args.min_leverage, args.max_leverage)
    eth_leverage = adaptive_leverage(eth_price, eth_atr, args.min_leverage, args.max_leverage)
    return SimPosition(
        mode="stat_arb",
        opened_ts=ts,
        z_score=current_z,
        entry_equity=equity,
        legs=[
            {"symbol": BTC, "side": "buy", "entry": btc_price, "notional": equity * args.margin_fraction * 0.70 * btc_leverage},
            {"symbol": ETH, "side": "sell", "entry": eth_price, "notional": equity * args.margin_fraction * 0.70 * eth_leverage},
        ],
    )


def try_open_trend(args: argparse.Namespace, ts: int, equity: float, btc_price: float, eth_price: float, btc_h: list[float], eth_h: list[float]) -> SimPosition | None:
    for symbol, price, values in [(BTC, btc_price, btc_h), (ETH, eth_price, eth_h)]:
        if len(values) < 60:
            continue
        ema20 = ema(values[-60:], 20)
        atr_value = atr_from_hourly(values)
        side = ""
        if price > ema20 + 2 * atr_value:
            side = "buy"
        elif price < ema20 - 2 * atr_value:
            side = "sell"
        if not side:
            continue
        leverage = adaptive_leverage(price, atr_value, args.min_leverage, args.max_leverage)
        return SimPosition(
            mode="trend",
            opened_ts=ts,
            z_score=0.0,
            entry_equity=equity,
            legs=[{"symbol": symbol, "side": side, "entry": price, "notional": equity * args.margin_fraction * 0.30 * leverage}],
        )
    return None


def position_notional(position: SimPosition) -> float:
    return sum(float(leg["notional"]) for leg in position.legs)


def trading_cost(notional: float, args: argparse.Namespace) -> float:
    return notional * (args.fee_rate + args.slippage_rate)


def position_pnl(position: SimPosition | None, btc_price: float, eth_price: float, args: argparse.Namespace) -> float:
    if position is None:
        return 0.0
    prices = {BTC: btc_price, ETH: eth_price}
    pnl = 0.0
    for leg in position.legs:
        entry = float(leg["entry"])
        price = prices[str(leg["symbol"])]
        direction = 1 if leg["side"] == "buy" else -1
        pnl += float(leg["notional"]) * direction * ((price - entry) / entry)
    return pnl


def hard_stop(position: SimPosition, btc_price: float, eth_price: float, stop_pct: float) -> bool:
    prices = {BTC: btc_price, ETH: eth_price}
    for leg in position.legs:
        entry = float(leg["entry"])
        price = prices[str(leg["symbol"])]
        if leg["side"] == "buy" and price <= entry * (1 - stop_pct):
            return True
        if leg["side"] == "sell" and price >= entry * (1 + stop_pct):
            return True
    return False


def summarize(initial: float, equity_curve: list[tuple[int, float]], trades: list[dict[str, Any]]) -> dict[str, Any]:
    if not equity_curve:
        return {}
    final_equity = equity_curve[-1][1]
    returns = []
    for (_, previous), (_, current) in zip(equity_curve, equity_curve[1:]):
        if previous:
            returns.append((current - previous) / previous)
    peak = equity_curve[0][1]
    max_dd = 0.0
    for _, equity in equity_curve:
        peak = max(peak, equity)
        if peak:
            max_dd = max(max_dd, (peak - equity) / peak)
    annual_factor = math.sqrt(365 * 24 * 60)
    sharpe = (statistics.mean(returns) / statistics.pstdev(returns) * annual_factor) if len(returns) > 2 and statistics.pstdev(returns) else 0.0
    wins = [trade["net_pnl"] for trade in trades if trade["net_pnl"] > 0]
    losses = [trade["net_pnl"] for trade in trades if trade["net_pnl"] < 0]
    avg_win = statistics.mean(wins) if wins else 0.0
    avg_loss = abs(statistics.mean(losses)) if losses else 0.0
    return {
        "initial_equity": initial,
        "final_equity": final_equity,
        "return_pct": (final_equity / initial - 1) * 100,
        "max_drawdown_pct": max_dd * 100,
        "sharpe": sharpe,
        "trades": len(trades),
        "win_rate_pct": len(wins) / len(trades) * 100 if trades else 0.0,
        "profit_loss_ratio": avg_win / avg_loss if avg_loss else 0.0,
        "gross_profit": sum(wins),
        "gross_loss": abs(sum(losses)),
    }


def write_report(path: Path, args: argparse.Namespace, result: dict[str, Any]) -> None:
    metrics = result["metrics"]
    path.parent.mkdir(parents=True, exist_ok=True)
    evolution = result["evolution"]
    lines = [
        "# 双核套利进化者 v2.0 一年 1m 回测报告",
        "",
        f"- 回测周期：{args.start} 至 {args.end}",
        "- 标的：BTC-USDT-SWAP / ETH-USDT-SWAP",
        "- 周期：1小时主信号 + 1分钟执行",
        f"- 成本：手续费 {args.fee_rate * 100:.3f}% + 滑点 {args.slippage_rate * 100:.3f}%",
        f"- 有效 1m 对齐样本：{result['bars']:,}",
        "",
        "## 核心指标",
        "",
        f"- 初始资金：{metrics.get('initial_equity', 0):,.2f} USDT",
        f"- 期末权益：{metrics.get('final_equity', 0):,.2f} USDT",
        f"- 收益率：{metrics.get('return_pct', 0):.2f}%",
        f"- 最大回撤：{metrics.get('max_drawdown_pct', 0):.2f}%",
        f"- 夏普比率：{metrics.get('sharpe', 0):.2f}",
        f"- 交易次数：{metrics.get('trades', 0)}",
        f"- 胜率：{metrics.get('win_rate_pct', 0):.2f}%",
        f"- 盈亏比：1:{metrics.get('profit_loss_ratio', 0):.2f}",
        "",
        "## 参数进化轨迹",
        "",
    ]
    if evolution:
        for item in evolution[-50:]:
            lines.append(f"- {item['ts']}：{item['old']} -> {item['new']}，样本 {item['sample']} 笔")
    else:
        lines.append("- 回测期间未触发参数变更，或样本不足。")
    lines.extend(["", "## 结论", "", "- 本报告由本地回测脚本自动生成，仅用于模拟盘研究，不构成实盘授权。"])
    path.write_text("\n".join(lines), encoding="utf-8")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--start", default="2025-06-27T00:00:00+00:00")
    parser.add_argument("--end", default="2026-06-27T00:00:00+00:00")
    parser.add_argument("--initial-equity", type=float, default=100_000)
    parser.add_argument("--fee-rate", type=float, default=0.0005)
    parser.add_argument("--slippage-rate", type=float, default=0.001)
    parser.add_argument("--margin-fraction", type=float, default=0.003)
    parser.add_argument("--risk-fraction", type=float, default=0.008)
    parser.add_argument("--hard-stop-pct", type=float, default=0.015)
    parser.add_argument("--time-stop-seconds", type=float, default=1800)
    parser.add_argument("--min-leverage", type=int, default=20)
    parser.add_argument("--max-leverage", type=int, default=80)
    parser.add_argument("--cache-dir", type=Path, default=ROOT / "data" / "okx_1m")
    parser.add_argument("--report-path", type=Path, default=ROOT / "reports" / "dual_core" / "Dual_Core_Backtest_1m_2025-06-27_2026-06-27.md")
    parser.add_argument("--max-pages-per-symbol", type=int, default=0)
    parser.add_argument("--sleep-seconds", type=float, default=0.12)
    parser.add_argument("--skip-fetch", action="store_true")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    load_dotenv(ROOT / ".env")
    start_ms = parse_time(args.start)
    end_ms = parse_time(args.end)
    client = OKXClient(config=OKXClientConfig(simulated_trading=True, timeout=12, max_retries=3, retry_delay_seconds=1))
    max_pages = args.max_pages_per_symbol or None
    if not args.skip_fetch:
        fetch_history(client, BTC, start_ms, end_ms, args.cache_dir / "BTC-USDT-SWAP_1m.csv", max_pages, args.sleep_seconds)
        fetch_history(client, ETH, start_ms, end_ms, args.cache_dir / "ETH-USDT-SWAP_1m.csv", max_pages, args.sleep_seconds)
    btc = load_cache(args.cache_dir / "BTC-USDT-SWAP_1m.csv")
    eth = load_cache(args.cache_dir / "ETH-USDT-SWAP_1m.csv")
    btc = [bar for bar in btc if start_ms <= bar.ts <= end_ms]
    eth = [bar for bar in eth if start_ms <= bar.ts <= end_ms]
    result = run_backtest(args, sorted(btc, key=lambda item: item.ts), sorted(eth, key=lambda item: item.ts))
    write_report(args.report_path, args, result)
    print(json.dumps({"report": str(args.report_path), "metrics": result["metrics"], "bars": result["bars"]}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
