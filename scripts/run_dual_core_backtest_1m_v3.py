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
from typing import Any, Callable

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from trading_system.execution.okx_client import OKXClient, OKXClientConfig, load_dotenv


BTC = "BTC-USDT-SWAP"
ETH = "ETH-USDT-SWAP"
BTC_INDEX = "BTC-USDT"
ETH_INDEX = "ETH-USDT"
STRATEGY_VERSION = "v3.1"


@dataclass(frozen=True)
class Bar:
    ts: int
    open: float
    high: float
    low: float
    close: float
    volume: float


@dataclass(frozen=True)
class FundingPoint:
    ts: int
    rate: float


@dataclass
class Position:
    mode: str
    opened_ts: int
    entry_z: float
    entry_equity: float
    legs: list[dict[str, float | str]]


def parse_time(value: str) -> int:
    return int(datetime.fromisoformat(value.replace("Z", "+00:00")).timestamp() * 1000)


def latest_complete_minute_ms() -> int:
    now = datetime.now(UTC)
    closed = now.replace(second=0, microsecond=0) - timedelta(minutes=1)
    return int(closed.timestamp() * 1000)


def iso_ms(ts: int) -> str:
    return datetime.fromtimestamp(ts / 1000, UTC).isoformat(timespec="minutes")


def load_cache(path: Path) -> list[Bar]:
    if not path.exists():
        return []
    rows: list[Bar] = []
    with path.open("r", encoding="utf-8", newline="") as file:
        for row in csv.DictReader(file):
            rows.append(Bar(int(row["ts"]), float(row["open"]), float(row["high"]), float(row["low"]), float(row["close"]), float(row["volume"])))
    return rows


def append_cache(path: Path, rows: list[Bar]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    write_header = not path.exists()
    with path.open("a", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=["ts", "open", "high", "low", "close", "volume"])
        if write_header:
            writer.writeheader()
        for row in rows:
            writer.writerow(row.__dict__)


def load_funding_cache(path: Path) -> list[FundingPoint]:
    if not path.exists():
        return []
    rows: list[FundingPoint] = []
    with path.open("r", encoding="utf-8", newline="") as file:
        for row in csv.DictReader(file):
            rows.append(FundingPoint(int(row["ts"]), float(row["rate"])))
    return rows


def append_funding_cache(path: Path, rows: list[FundingPoint]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    write_header = not path.exists()
    with path.open("a", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=["ts", "rate"])
        if write_header:
            writer.writeheader()
        for row in rows:
            writer.writerow(row.__dict__)


def fetch_funding_history(
    client: OKXClient,
    inst_id: str,
    start_ms: int,
    end_ms: int,
    cache_path: Path,
    max_pages: int | None,
    sleep_seconds: float,
) -> list[FundingPoint]:
    existing = load_funding_cache(cache_path)
    existing_ts = {item.ts for item in existing}
    cursor = min((item.ts for item in existing), default=end_ms + 1)
    pages = 0
    while cursor > start_ms:
        response = client.get_funding_rate_history(inst_id=inst_id, after=str(cursor), limit=100)
        rows = response.get("data") or []
        if not rows:
            break
        new_rows: list[FundingPoint] = []
        for row in rows:
            ts = int(row.get("fundingTime") or 0)
            if ts < start_ms or ts > end_ms or ts in existing_ts:
                continue
            new_rows.append(FundingPoint(ts=ts, rate=float(row.get("fundingRate") or 0.0)))
            existing_ts.add(ts)
        if new_rows:
            append_funding_cache(cache_path, new_rows)
            existing.extend(new_rows)
        next_cursor = min(int(row.get("fundingTime") or cursor) for row in rows)
        if next_cursor >= cursor:
            break
        cursor = next_cursor
        pages += 1
        if max_pages is not None and pages >= max_pages:
            break
        time.sleep(sleep_seconds)
    return sorted([item for item in existing if start_ms <= item.ts <= end_ms], key=lambda item: item.ts)


def fetch_series(
    client: OKXClient,
    method: Callable[..., dict[str, Any]],
    inst_id: str,
    start_ms: int,
    end_ms: int,
    cache_path: Path,
    max_pages: int | None,
    sleep_seconds: float,
) -> list[Bar]:
    existing = load_cache(cache_path)
    existing_ts = {bar.ts for bar in existing}
    cursor = min((bar.ts for bar in existing), default=end_ms + 60_000)
    pages = 0
    while cursor > start_ms:
        response = method(inst_id=inst_id, bar="1m", limit=100, after=str(cursor))
        rows = response.get("data") or []
        if not rows:
            break
        new_rows: list[Bar] = []
        for row in rows:
            ts = int(row[0])
            if ts < start_ms or ts > end_ms or ts in existing_ts:
                continue
            new_rows.append(Bar(ts, float(row[1]), float(row[2]), float(row[3]), float(row[4]), float(row[5] or 0)))
            existing_ts.add(ts)
        if new_rows:
            append_cache(cache_path, new_rows)
            existing.extend(new_rows)
        next_cursor = min(int(row[0]) for row in rows)
        if next_cursor >= cursor:
            break
        cursor = next_cursor
        pages += 1
        if max_pages is not None and pages >= max_pages:
            break
        time.sleep(sleep_seconds)
    return sorted([bar for bar in existing if start_ms <= bar.ts <= end_ms], key=lambda item: item.ts)


def hourly_close(bars: list[Bar]) -> dict[int, float]:
    result: dict[int, float] = {}
    for bar in bars:
        result[bar.ts - (bar.ts % 3_600_000)] = bar.close
    return result


def ridge_ols(y: list[float], x: list[float], ridge: float = 1e-6) -> tuple[float, float]:
    ym = sum(y) / len(y)
    xm = sum(x) / len(x)
    var_y = sum((item - ym) ** 2 for item in y)
    cov = sum((yv - ym) * (xv - xm) for xv, yv in zip(x, y))
    beta = cov / (var_y + ridge) if var_y else 0.0
    return xm - beta * ym, beta


def corr(a: list[float], b: list[float]) -> float:
    am = sum(a) / len(a)
    bm = sum(b) / len(b)
    cov = sum((x - am) * (y - bm) for x, y in zip(a, b))
    av = math.sqrt(sum((x - am) ** 2 for x in a))
    bv = math.sqrt(sum((y - bm) ** 2 for y in b))
    return cov / (av * bv) if av and bv else 0.0


def half_life(residuals: list[float]) -> float:
    if len(residuals) < 20:
        return 999.0
    lag = residuals[:-1]
    delta = [residuals[i] - residuals[i - 1] for i in range(1, len(residuals))]
    _, beta = ridge_ols(lag, delta)
    return -math.log(2) / beta if beta < 0 else 999.0


def hurst(values: list[float]) -> float:
    if len(values) < 80:
        return 0.5
    points = []
    for lag in [2, 4, 8, 16, 32]:
        diffs = [values[i] - values[i - lag] for i in range(lag, len(values))]
        std = statistics.pstdev(diffs) if len(diffs) > 2 else 0.0
        if std:
            points.append((math.log(lag), math.log(std)))
    if len(points) < 2:
        return 0.5
    xs, ys = zip(*points)
    _, slope = ridge_ols(list(xs), list(ys))
    return max(0.0, min(1.0, slope))


def cointegration_pvalues(x: list[float], y: list[float], residuals: list[float]) -> tuple[float, float]:
    try:
        from statsmodels.tsa.stattools import adfuller, coint  # type: ignore

        return float(adfuller(residuals, autolag="AIC")[1]), float(coint(x, y, autolag="AIC")[1])
    except Exception:
        return 1.0, 1.0


def market_state(vol_btc: float, vol_eth: float, beta_jump: float, correlation: float, args: argparse.Namespace) -> str:
    avg_vol = (vol_btc + vol_eth) / 2
    if correlation < args.min_corr or beta_jump > args.max_beta_jump:
        return "unstable"
    if avg_vol <= args.low_volatility_pct and beta_jump <= args.max_beta_jump * 0.5:
        return "stable"
    if avg_vol <= args.high_volatility_pct:
        return "medium"
    return "high_volatility"


def state_thresholds(q95: float, state: str, args: argparse.Namespace, funding_adjustment: float = 0.0) -> tuple[float, float]:
    if state == "stable":
        entry, stop = max(1.8, min(2.1, q95)), max(3.2, min(3.5, args.stop_z - 0.2))
    elif state == "medium":
        entry, stop = max(2.1, min(2.4, q95)), max(3.5, min(3.8, args.stop_z))
    else:
        entry, stop = max(2.4, min(2.8, q95)), max(3.8, min(4.2, args.stop_z + 0.4))
    return max(args.min_entry_z, min(args.max_entry_z, entry + funding_adjustment)), stop


def robust_z_state(btc_h: list[float], eth_h: list[float], regression_window: int, z_window: int, args: argparse.Namespace, previous_beta: float) -> dict[str, float | str]:
    x_reg = [math.log(item) for item in btc_h[-regression_window:]]
    y_reg = [math.log(item) for item in eth_h[-regression_window:]]
    alpha, beta = ridge_ols(y_reg, x_reg)
    residuals_reg = [xv - alpha - beta * yv for xv, yv in zip(x_reg, y_reg)]
    beta_jump = abs(beta - previous_beta) / abs(previous_beta) if previous_beta else 0.0
    x_z = [math.log(item) for item in btc_h[-z_window:]]
    y_z = [math.log(item) for item in eth_h[-z_window:]]
    residuals = [xv - alpha - beta * yv for xv, yv in zip(x_z, y_z)]
    median = statistics.median(residuals)
    mad = statistics.median(abs(item - median) for item in residuals) or 1e-9
    z = (residuals[-1] - median) / (1.4826 * mad)
    abs_z = sorted(abs(item - median) / (1.4826 * mad) for item in residuals)
    q95 = abs_z[min(len(abs_z) - 1, int(len(abs_z) * 0.95))]
    adf_pvalue, engle_granger_pvalue = cointegration_pvalues(x_reg, y_reg, residuals_reg)
    btc_atr_pct = atr_proxy(btc_h[-80:]) / max(btc_h[-1], 1e-9)
    eth_atr_pct = atr_proxy(eth_h[-80:]) / max(eth_h[-1], 1e-9)
    correlation = corr(x_reg, y_reg)
    state = market_state(btc_atr_pct, eth_atr_pct, beta_jump, correlation, args)
    entry_z, stop_z = state_thresholds(q95, state, args)
    return {
        "alpha": alpha,
        "beta": beta,
        "z": z,
        "entry_z": entry_z,
        "stop_z": stop_z,
        "corr": correlation,
        "half_life": half_life(residuals_reg),
        "hurst": hurst(residuals_reg),
        "adf_pvalue": adf_pvalue,
        "engle_granger_pvalue": engle_granger_pvalue,
        "market_state": state,
        "volatility_btc": btc_atr_pct,
        "volatility_eth": eth_atr_pct,
        "beta_jump": beta_jump,
    }


def ema(values: list[float], period: int) -> float:
    alpha = 2 / (period + 1)
    current = values[0]
    for value in values[1:]:
        current = alpha * value + (1 - alpha) * current
    return current


def atr_proxy(values: list[float], period: int = 14) -> float:
    diffs = [abs(values[i] - values[i - 1]) for i in range(1, len(values))]
    window = diffs[-period:]
    return sum(window) / len(window) if window else 0.0


def dynamic_time_stop_seconds(half_life_hours: float, args: argparse.Namespace) -> float:
    hours = max(args.min_dynamic_time_stop_hours, min(args.max_dynamic_time_stop_hours, half_life_hours * args.half_life_hold_multiplier))
    return hours * 3600


def volatility_neutral_weights(beta: float, vol_btc: float, vol_eth: float) -> tuple[float, float]:
    btc_raw = 1.0 / max(vol_btc, 1e-6)
    eth_raw = max(abs(beta), 0.1) / max(vol_eth, 1e-6)
    total = btc_raw + eth_raw
    return (btc_raw / total, eth_raw / total) if total else (0.5, 0.5)


def run_backtest(args: argparse.Namespace, data: dict[str, list[Bar]]) -> dict[str, Any]:
    btc_index_h = hourly_close(data["btc_index"])
    eth_index_h = hourly_close(data["eth_index"])
    btc_mark = {bar.ts: bar.close for bar in data["btc_mark"]}
    eth_mark = {bar.ts: bar.close for bar in data["eth_mark"]}
    common_ts = sorted(set(btc_mark) & set(eth_mark))
    hourly_keys: list[int] = []
    equity = args.initial_equity
    peak = equity
    position: Position | None = None
    trades: list[dict[str, Any]] = []
    equity_curve: list[tuple[int, float]] = []
    funding_paid = 0.0
    funding_events = 0
    funding_by_ts = {
        BTC: {item.ts - (item.ts % 60_000): item.rate for item in data.get("btc_funding", [])},
        ETH: {item.ts - (item.ts % 60_000): item.rate for item in data.get("eth_funding", [])},
    }
    latest_state: dict[str, Any] = {}
    previous_beta = 0.0
    for ts in common_ts:
        hour = ts - (ts % 3_600_000)
        if ts % 3_600_000 == 60_000:
            hourly_keys = [key for key in sorted(btc_index_h) if key < hour and key in eth_index_h]
            if len(hourly_keys) >= args.regression_window_hours:
                btc_h = [btc_index_h[key] for key in hourly_keys]
                eth_h = [eth_index_h[key] for key in hourly_keys]
                latest_state = robust_z_state(btc_h, eth_h, args.regression_window_hours, args.z_window_hours, args, previous_beta)
                previous_beta = float(latest_state["beta"])
        if not latest_state:
            equity_curve.append((ts, equity))
            continue
        marks = {BTC: btc_mark[ts], ETH: eth_mark[ts]}
        if position:
            funding = funding_pnl(position, funding_by_ts, ts)
            if funding:
                equity += funding
                funding_paid -= funding
                funding_events += 1
        unrealized = pnl(position, marks) if position else 0.0
        if position:
            reason = ""
            if position.mode == "stat_arb" and abs(latest_state["z"]) <= args.exit_z:
                reason = "z_mean_reversion"
            elif position.mode == "stat_arb" and abs(float(latest_state["z"])) >= float(latest_state.get("stop_z", args.stop_z)):
                reason = "spread_stop_z"
            elif unrealized <= -position.entry_equity * args.portfolio_stop_fraction:
                reason = "portfolio_stop"
            elif position.mode == "stat_arb" and ts - position.opened_ts >= dynamic_time_stop_seconds(float(latest_state["half_life"]), args) * 1000:
                reason = "dynamic_half_life_time_stop"
            elif position.mode != "stat_arb" and ts - position.opened_ts >= args.time_stop_seconds * 1000:
                reason = "time_stop"
            if reason:
                close_cost = cost(notional(position), args)
                net = unrealized - close_cost
                equity += net
                trades.append({"opened": iso_ms(position.opened_ts), "closed": iso_ms(ts), "mode": position.mode, "net_pnl": net, "reason": reason, "entry_z": position.entry_z})
                position = None
                unrealized = 0.0
        if position is None:
            allowed = (
                float(latest_state["corr"]) > args.min_corr
                and float(latest_state["adf_pvalue"]) < args.max_adf_pvalue
                and float(latest_state["engle_granger_pvalue"]) < args.max_engle_granger_pvalue
                and float(latest_state["hurst"]) < args.max_hurst
                and args.min_half_life_hours <= float(latest_state["half_life"]) <= args.max_half_life_hours
                and float(latest_state["beta_jump"]) <= args.max_beta_jump
                and str(latest_state.get("market_state")) in {"stable", "medium"}
            )
            expected_cost = 4 * (args.fee_rate + args.slippage_rate)
            expected_edge = max(0.0, (abs(float(latest_state["z"])) - args.exit_z) * args.edge_per_z_pct)
            if allowed and abs(float(latest_state["z"])) >= float(latest_state["entry_z"]) and expected_edge > 2 * expected_cost:
                gross = min(
                    equity * args.stat_risk_fraction / args.stat_stop_distance_pct,
                    equity * args.stat_max_gross_leverage,
                )
                side_btc = "sell" if float(latest_state["z"]) > 0 else "buy"
                side_eth = "buy" if float(latest_state["z"]) > 0 else "sell"
                btc_weight, eth_weight = volatility_neutral_weights(float(latest_state["beta"]), float(latest_state["volatility_btc"]), float(latest_state["volatility_eth"]))
                position = Position(
                    "stat_arb",
                    ts,
                    float(latest_state["z"]),
                    equity,
                    [
                        {"symbol": BTC, "side": side_btc, "entry": marks[BTC], "notional": gross * btc_weight},
                        {"symbol": ETH, "side": side_eth, "entry": marks[ETH], "notional": gross * eth_weight},
                    ],
                )
                equity -= cost(notional(position), args)
            else:
                trend = try_trend(args, ts, equity, marks, hourly_keys, btc_index_h, eth_index_h)
                if trend:
                    position = trend
                    equity -= cost(notional(position), args)
        total = equity + (pnl(position, marks) if position else 0.0)
        peak = max(peak, total)
        equity_curve.append((ts, total))
    metrics = summarize(args.initial_equity, equity_curve, trades)
    metrics["funding_paid"] = funding_paid
    metrics["funding_events"] = funding_events
    return {"metrics": metrics, "trades": trades, "bars": len(common_ts)}


def try_trend(args: argparse.Namespace, ts: int, equity: float, marks: dict[str, float], keys: list[int], btc_h: dict[int, float], eth_h: dict[int, float]) -> Position | None:
    for symbol, hist in [(BTC, btc_h), (ETH, eth_h)]:
        values = [hist[key] for key in keys[-80:] if key in hist]
        if len(values) < 40:
            continue
        e20 = ema(values[-40:], 20)
        e20_prev = ema(values[-45:-5], 20)
        atr = atr_proxy(values)
        mark = marks[symbol]
        side = ""
        if mark > e20 + 1.5 * atr and e20 > e20_prev:
            side = "buy"
        elif mark < e20 - 1.5 * atr and e20 < e20_prev:
            side = "sell"
        if side:
            stop_distance = max(atr * 1.5 / max(mark, 1e-9), 0.003)
            gross = min(equity * args.trend_risk_fraction / stop_distance, equity * args.trend_max_gross_leverage)
            return Position("trend", ts, 0.0, equity, [{"symbol": symbol, "side": side, "entry": mark, "notional": gross}])
    return None


def notional(position: Position | None) -> float:
    return sum(float(leg["notional"]) for leg in position.legs) if position else 0.0


def cost(gross_notional: float, args: argparse.Namespace) -> float:
    return gross_notional * (args.fee_rate + args.slippage_rate)


def pnl(position: Position | None, marks: dict[str, float]) -> float:
    if not position:
        return 0.0
    result = 0.0
    for leg in position.legs:
        entry = float(leg["entry"])
        mark = marks[str(leg["symbol"])]
        direction = 1 if leg["side"] == "buy" else -1
        result += float(leg["notional"]) * direction * ((mark - entry) / entry)
    return result


def funding_pnl(position: Position | None, funding_by_ts: dict[str, dict[int, float]], ts: int) -> float:
    if not position:
        return 0.0
    result = 0.0
    for leg in position.legs:
        symbol = str(leg["symbol"])
        rate = funding_by_ts.get(symbol, {}).get(ts)
        if rate is None:
            continue
        notional_value = float(leg["notional"])
        # Positive funding: longs pay shorts. Negative funding: shorts pay longs.
        result += -notional_value * rate if leg["side"] == "buy" else notional_value * rate
    return result


def summarize(initial: float, equity_curve: list[tuple[int, float]], trades: list[dict[str, Any]]) -> dict[str, Any]:
    if not equity_curve:
        return {}
    returns = [(b[1] - a[1]) / a[1] for a, b in zip(equity_curve, equity_curve[1:]) if a[1]]
    peak = equity_curve[0][1]
    max_dd = 0.0
    for _, equity in equity_curve:
        peak = max(peak, equity)
        max_dd = max(max_dd, (peak - equity) / peak if peak else 0.0)
    sharpe = 0.0
    if len(returns) > 2 and statistics.pstdev(returns):
        sharpe = statistics.mean(returns) / statistics.pstdev(returns) * math.sqrt(365 * 24 * 60)
    wins = [trade["net_pnl"] for trade in trades if trade["net_pnl"] > 0]
    losses = [trade["net_pnl"] for trade in trades if trade["net_pnl"] < 0]
    avg_win = statistics.mean(wins) if wins else 0.0
    avg_loss = abs(statistics.mean(losses)) if losses else 0.0
    return {
        "initial_equity": initial,
        "final_equity": equity_curve[-1][1],
        "return_pct": (equity_curve[-1][1] / initial - 1) * 100,
        "max_drawdown_pct": max_dd * 100,
        "sharpe": sharpe,
        "trades": len(trades),
        "win_rate_pct": len(wins) / len(trades) * 100 if trades else 0.0,
        "profit_loss_ratio": avg_win / avg_loss if avg_loss else 0.0,
        "stat_trades": sum(1 for trade in trades if trade["mode"] == "stat_arb"),
        "trend_trades": sum(1 for trade in trades if trade["mode"] == "trend"),
    }


def write_report(path: Path, args: argparse.Namespace, result: dict[str, Any], end_ms: int) -> None:
    m = result["metrics"]
    path.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        "# 双核套利进化者 V3.1 一年 1m 回测报告",
        "",
        f"- 回测开始：{args.start}",
        f"- 回测结束：{iso_ms(end_ms)}（最近完整 1分钟K线，避免未来函数）",
        "- 数据：last price、mark price、index price 1m K线",
        "- 信号：1小时收盘后生成，下一根1分钟执行",
        f"- 成本：手续费 {args.fee_rate * 100:.3f}% + 滑点 {args.slippage_rate * 100:.3f}%",
        "- 资金费率：按 OKX funding-rate-history 在结算时间点对持仓名义扣/收。",
        "",
        "## 核心指标",
        "",
        f"- 有效样本：{result['bars']:,} 根 1m",
        f"- 初始权益：{m.get('initial_equity', 0):,.2f} USDT",
        f"- 期末权益：{m.get('final_equity', 0):,.2f} USDT",
        f"- 收益率：{m.get('return_pct', 0):.2f}%",
        f"- 最大回撤：{m.get('max_drawdown_pct', 0):.2f}%",
        f"- 夏普比率：{m.get('sharpe', 0):.2f}",
        f"- 胜率：{m.get('win_rate_pct', 0):.2f}%",
        f"- 盈亏比：1:{m.get('profit_loss_ratio', 0):.2f}",
        f"- 总交易：{m.get('trades', 0)}",
        f"- 统计套利交易：{m.get('stat_trades', 0)}",
        f"- 趋势增强交易：{m.get('trend_trades', 0)}",
        f"- 资金费率事件：{m.get('funding_events', 0)}",
        f"- 资金费率净支付：{m.get('funding_paid', 0):,.4f} USDT",
        "",
        "## 参数轨迹",
        "",
        "- V3.1 使用真实 ADF + Engle-Granger 协整检验；若环境缺少 statsmodels，则统计套利冻结新开仓。",
        "- 参数晋升继续采用 shadow mode：连续 48-72 小时优于基准后，仍需人工批准。",
    ]
    path.write_text("\n".join(lines), encoding="utf-8")


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser()
    parser.add_argument("--start", default="2025-06-27T00:00:00+00:00")
    parser.add_argument("--end", default="")
    parser.add_argument("--initial-equity", type=float, default=100_000)
    parser.add_argument("--fee-rate", type=float, default=0.0005)
    parser.add_argument("--slippage-rate", type=float, default=0.001)
    parser.add_argument("--stat-risk-fraction", type=float, default=0.003)
    parser.add_argument("--trend-risk-fraction", type=float, default=0.001)
    parser.add_argument("--portfolio-stop-fraction", type=float, default=0.005)
    parser.add_argument("--stat-stop-distance-pct", type=float, default=0.008)
    parser.add_argument("--stat-max-gross-leverage", type=float, default=4.0)
    parser.add_argument("--trend-max-gross-leverage", type=float, default=1.5)
    parser.add_argument("--edge-per-z-pct", type=float, default=0.004)
    parser.add_argument("--exit-z", type=float, default=0.5)
    parser.add_argument("--stop-z", type=float, default=3.6)
    parser.add_argument("--min-entry-z", type=float, default=1.8)
    parser.add_argument("--max-entry-z", type=float, default=2.8)
    parser.add_argument("--min-corr", type=float, default=0.75)
    parser.add_argument("--max-adf-pvalue", type=float, default=0.05)
    parser.add_argument("--max-engle-granger-pvalue", type=float, default=0.05)
    parser.add_argument("--max-hurst", type=float, default=0.48)
    parser.add_argument("--min-half-life-hours", type=float, default=4)
    parser.add_argument("--max-half-life-hours", type=float, default=48)
    parser.add_argument("--low-volatility-pct", type=float, default=0.008)
    parser.add_argument("--high-volatility-pct", type=float, default=0.018)
    parser.add_argument("--half-life-hold-multiplier", type=float, default=2.0)
    parser.add_argument("--min-dynamic-time-stop-hours", type=float, default=6)
    parser.add_argument("--max-dynamic-time-stop-hours", type=float, default=120)
    parser.add_argument("--max-beta-jump", type=float, default=0.18)
    parser.add_argument("--time-stop-seconds", type=float, default=1800)
    parser.add_argument("--regression-window-hours", type=int, default=1440)
    parser.add_argument("--z-window-hours", type=int, default=240)
    parser.add_argument("--cache-dir", type=Path, default=ROOT / "data" / "okx_1m_v3")
    parser.add_argument("--report-path", type=Path, default=ROOT / "reports" / "dual_core" / "Dual_Core_V3_Backtest_1m.md")
    parser.add_argument("--max-pages-per-series", type=int, default=0)
    parser.add_argument("--sleep-seconds", type=float, default=0.12)
    parser.add_argument("--skip-fetch", action="store_true")
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    load_dotenv(ROOT / ".env")
    start_ms = parse_time(args.start)
    requested_end = parse_time(args.end) if args.end else latest_complete_minute_ms()
    end_ms = min(requested_end, latest_complete_minute_ms())
    client = OKXClient(config=OKXClientConfig(simulated_trading=True, timeout=12, max_retries=3, retry_delay_seconds=1))
    max_pages = args.max_pages_per_series or None
    series = {
        "btc_last": (client.get_history_candles, BTC),
        "eth_last": (client.get_history_candles, ETH),
        "btc_mark": (client.get_history_mark_price_candles, BTC),
        "eth_mark": (client.get_history_mark_price_candles, ETH),
        "btc_index": (client.get_history_index_candles, BTC_INDEX),
        "eth_index": (client.get_history_index_candles, ETH_INDEX),
    }
    data: dict[str, list[Bar]] = {}
    for name, (method, inst_id) in series.items():
        path = args.cache_dir / f"{name}_1m.csv"
        if not args.skip_fetch:
            fetch_series(client, method, inst_id, start_ms, end_ms, path, max_pages, args.sleep_seconds)
        data[name] = [bar for bar in load_cache(path) if start_ms <= bar.ts <= end_ms]
    funding_data: dict[str, list[FundingPoint]] = {}
    for name, inst_id in {"btc_funding": BTC, "eth_funding": ETH}.items():
        path = args.cache_dir / f"{name}.csv"
        if not args.skip_fetch:
            fetch_funding_history(client, inst_id, start_ms, end_ms, path, max_pages, args.sleep_seconds)
        funding_data[name] = [item for item in load_funding_cache(path) if start_ms <= item.ts <= end_ms]
    data.update(funding_data)  # type: ignore[arg-type]
    result = run_backtest(args, data)
    write_report(args.report_path, args, result, end_ms)
    print(json.dumps({"report": str(args.report_path), "metrics": result["metrics"], "bars": result["bars"]}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
