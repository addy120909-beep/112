"""
BTC/USDT 20 倍杠杆模拟交易模型

重要说明：
1. 本脚本只做“模拟交易 / 纸上交易”，不会发真实订单。
2. 不需要填写 OKX API Key，也不要把真实 API Key 发给任何人。
3. 20 倍杠杆风险极高，本脚本用于学习和研究，不构成投资建议。
4. 程序会尽量模拟 10 笔交易，并统计胜率、收益率、最大回撤等指标。

运行前安装依赖：
    pip install ccxt pandas

运行方式：
    python btc_20x_paper_trader.py
"""

from __future__ import annotations

from dataclasses import dataclass
import sys

import ccxt
import pandas as pd


@dataclass
class Trade:
    """保存一笔模拟交易的结果。"""

    direction: str
    entry_time: pd.Timestamp
    exit_time: pd.Timestamp
    entry_price: float
    exit_price: float
    margin_return_pct: float
    net_pnl_usdt: float
    reason: str
    is_win: bool


def download_ohlcv(
    symbol: str = "BTC/USDT",
    timeframe: str = "5m",
    limit: int = 1000,
) -> pd.DataFrame:
    """从 OKX 下载最近 limit 根 K 线，并转换成 DataFrame。"""

    exchange = ccxt.okx({"enableRateLimit": True})
    batch_limit = 300

    try:
        exchange.load_markets()

        timeframe_ms = exchange.parse_timeframe(timeframe) * 1000
        since = exchange.milliseconds() - (limit + 2) * timeframe_ms

        ohlcv = []
        while len(ohlcv) < limit:
            batch = exchange.fetch_ohlcv(
                symbol=symbol,
                timeframe=timeframe,
                since=since,
                limit=batch_limit,
            )

            if not batch:
                break

            ohlcv.extend(batch)
            since = batch[-1][0] + 1

            if len(batch) < batch_limit:
                break

    except ccxt.NetworkError as error:
        print(f"网络连接错误，请检查网络后重试：{error}")
        sys.exit(1)
    except ccxt.ExchangeError as error:
        print(f"OKX 返回错误，请检查交易对或参数：{error}")
        sys.exit(1)

    df = pd.DataFrame(
        ohlcv,
        columns=["timestamp", "open", "high", "low", "close", "volume"],
    )

    df = df.drop_duplicates(subset=["timestamp"])
    df = df.sort_values("timestamp")
    df = df.tail(limit)
    df = df.reset_index(drop=True)

    df["datetime"] = pd.to_datetime(df["timestamp"], unit="ms", utc=True)

    return df[
        [
            "datetime",
            "timestamp",
            "open",
            "high",
            "low",
            "close",
            "volume",
        ]
    ]


def add_indicators(df: pd.DataFrame) -> pd.DataFrame:
    """添加交易模型需要用到的技术指标。"""

    result = df.copy()

    # EMA 是指数移动平均线。
    # fast_ema 对短期价格更敏感，slow_ema 更平滑。
    result["fast_ema"] = result["close"].ewm(span=12, adjust=False).mean()
    result["slow_ema"] = result["close"].ewm(span=36, adjust=False).mean()

    # 计算 RSI，用来粗略判断市场是否过热或过冷。
    delta = result["close"].diff()
    gain = delta.clip(lower=0)
    loss = -delta.clip(upper=0)
    avg_gain = gain.rolling(window=14).mean()
    avg_loss = loss.rolling(window=14).mean()
    rs = avg_gain / avg_loss
    result["rsi"] = 100 - (100 / (1 + rs))

    # 计算 ATR，用来衡量价格波动幅度。
    high_low = result["high"] - result["low"]
    high_close = (result["high"] - result["close"].shift()).abs()
    low_close = (result["low"] - result["close"].shift()).abs()
    true_range = pd.concat([high_low, high_close, low_close], axis=1).max(axis=1)
    result["atr"] = true_range.rolling(window=14).mean()

    return result


def backtest_20x_paper_trades(
    df: pd.DataFrame,
    max_trades: int = 10,
    leverage: int = 20,
    initial_equity: float = 1000.0,
    margin_per_trade: float = 100.0,
    fee_rate: float = 0.0005,
    take_profit_pct: float = 0.004,
    stop_loss_pct: float = 0.0025,
    max_hold_bars: int = 24,
) -> tuple[list[Trade], float, float]:
    """
    回测一个简单的 20 倍杠杆模拟策略。

    参数说明：
    max_trades: 最多模拟几笔交易
    leverage: 杠杆倍数，20 表示 20 倍
    initial_equity: 初始模拟本金
    margin_per_trade: 每笔交易使用多少保证金
    fee_rate: 单边手续费率，这里用 0.05% 做保守估算
    take_profit_pct: 标的价格上涨/下跌多少时止盈，例如 0.004 表示 0.4%
    stop_loss_pct: 标的价格反向波动多少时止损，例如 0.0025 表示 0.25%
    max_hold_bars: 最多持有多少根 K 线，24 根 5 分钟 K 线约等于 2 小时
    """

    trades: list[Trade] = []
    equity = initial_equity
    equity_curve = [equity]

    # 从第 40 根开始，是为了让 EMA、RSI、ATR 等指标有足够历史数据。
    index = 40

    while index < len(df) - 2 and len(trades) < max_trades:
        current = df.iloc[index]
        previous = df.iloc[index - 1]

        direction = ""

        # 多头信号：
        # 快 EMA 上穿慢 EMA，且 RSI 不在明显过热区域。
        long_signal = (
            previous["fast_ema"] <= previous["slow_ema"]
            and current["fast_ema"] > current["slow_ema"]
            and current["rsi"] < 68
        )

        # 空头信号：
        # 快 EMA 下穿慢 EMA，且 RSI 不在明显过冷区域。
        short_signal = (
            previous["fast_ema"] >= previous["slow_ema"]
            and current["fast_ema"] < current["slow_ema"]
            and current["rsi"] > 32
        )

        if long_signal:
            direction = "long"
        elif short_signal:
            direction = "short"
        else:
            index += 1
            continue

        entry_index = index + 1
        entry = df.iloc[entry_index]
        entry_price = float(entry["open"])

        if direction == "long":
            take_profit_price = entry_price * (1 + take_profit_pct)
            stop_loss_price = entry_price * (1 - stop_loss_pct)
        else:
            take_profit_price = entry_price * (1 - take_profit_pct)
            stop_loss_price = entry_price * (1 + stop_loss_pct)

        exit_index = min(entry_index + max_hold_bars, len(df) - 1)
        exit_price = float(df.iloc[exit_index]["close"])
        reason = "time_exit"

        # 从入场后的每根 K 线检查是否触发止盈或止损。
        for scan_index in range(entry_index, exit_index + 1):
            candle = df.iloc[scan_index]

            if direction == "long":
                hit_stop = candle["low"] <= stop_loss_price
                hit_take = candle["high"] >= take_profit_price
            else:
                hit_stop = candle["high"] >= stop_loss_price
                hit_take = candle["low"] <= take_profit_price

            # 同一根 K 线同时碰到止盈和止损时，保守按先止损处理。
            if hit_stop:
                exit_index = scan_index
                exit_price = stop_loss_price
                reason = "stop_loss"
                break

            if hit_take:
                exit_index = scan_index
                exit_price = take_profit_price
                reason = "take_profit"
                break

        if direction == "long":
            price_return_pct = (exit_price - entry_price) / entry_price
        else:
            price_return_pct = (entry_price - exit_price) / entry_price

        # 杠杆后的保证金收益率。
        gross_margin_return_pct = price_return_pct * leverage

        # 手续费按名义本金计算。
        # 名义本金 = 保证金 * 杠杆。
        notional = margin_per_trade * leverage
        total_fee = notional * fee_rate * 2
        fee_pct_on_margin = total_fee / margin_per_trade

        net_margin_return_pct = gross_margin_return_pct - fee_pct_on_margin
        net_pnl = margin_per_trade * net_margin_return_pct
        equity += net_pnl
        equity_curve.append(equity)

        trade = Trade(
            direction=direction,
            entry_time=entry["datetime"],
            exit_time=df.iloc[exit_index]["datetime"],
            entry_price=entry_price,
            exit_price=exit_price,
            margin_return_pct=net_margin_return_pct * 100,
            net_pnl_usdt=net_pnl,
            reason=reason,
            is_win=net_pnl > 0,
        )
        trades.append(trade)

        # 交易结束后，跳到出场 K 线之后继续寻找下一笔交易。
        index = exit_index + 1

    max_drawdown_pct = calculate_max_drawdown(equity_curve)
    return trades, equity, max_drawdown_pct


def calculate_max_drawdown(equity_curve: list[float]) -> float:
    """计算最大回撤百分比。"""

    peak = equity_curve[0]
    max_drawdown = 0.0

    for equity in equity_curve:
        if equity > peak:
            peak = equity

        drawdown = (peak - equity) / peak
        max_drawdown = max(max_drawdown, drawdown)

    return max_drawdown * 100


def print_report(
    trades: list[Trade],
    initial_equity: float,
    final_equity: float,
    max_drawdown_pct: float,
) -> None:
    """打印模拟交易报告。"""

    print("====== BTC/USDT 20 倍杠杆模拟交易报告 ======")
    print(f"初始模拟本金：{initial_equity:.2f} USDT")
    print(f"最终模拟权益：{final_equity:.2f} USDT")
    print(f"总收益：{final_equity - initial_equity:.2f} USDT")
    print(f"最大回撤：{max_drawdown_pct:.2f}%")
    print(f"交易笔数：{len(trades)}")

    if trades:
        win_count = sum(trade.is_win for trade in trades)
        win_rate = win_count / len(trades) * 100
        print(f"盈利笔数：{win_count}")
        print(f"胜率：{win_rate:.2f}%")
    else:
        print("盈利笔数：0")
        print("胜率：0.00%")

    print()
    print("交易明细：")

    for number, trade in enumerate(trades, start=1):
        print(
            f"{number:02d}. "
            f"方向={trade.direction:5s} | "
            f"入场={trade.entry_time} @ {trade.entry_price:.2f} | "
            f"出场={trade.exit_time} @ {trade.exit_price:.2f} | "
            f"保证金收益率={trade.margin_return_pct:7.2f}% | "
            f"盈亏={trade.net_pnl_usdt:8.2f} USDT | "
            f"原因={trade.reason}"
        )

    print()
    print("提醒：模拟结果不代表未来收益，尤其不代表真实 20 倍杠杆交易能稳定盈利。")


def main() -> None:
    """程序入口。"""

    symbol = "BTC/USDT"
    timeframe = "5m"
    limit = 1000
    initial_equity = 1000.0

    print("正在从 OKX 下载公开行情数据...")
    df = download_ohlcv(symbol=symbol, timeframe=timeframe, limit=limit)
    df = add_indicators(df)

    trades, final_equity, max_drawdown_pct = backtest_20x_paper_trades(
        df=df,
        max_trades=10,
        leverage=20,
        initial_equity=initial_equity,
        margin_per_trade=100.0,
    )

    print_report(
        trades=trades,
        initial_equity=initial_equity,
        final_equity=final_equity,
        max_drawdown_pct=max_drawdown_pct,
    )


if __name__ == "__main__":
    main()
