"""
BTC 量化研究入门脚本

功能：
1. 使用 ccxt 连接 OKX 交易所
2. 下载 BTC/USDT 最近 1000 根 5 分钟 K 线
3. 保存为 pandas DataFrame
4. 显示前 5 行数据
5. 生成一张可视化图表：上方是收盘价，下方是成交量

运行前请先安装依赖：
    pip install ccxt pandas matplotlib

推荐使用 Python 3.11 运行：
    python btc_okx_5m_research.py
"""

from __future__ import annotations

from pathlib import Path
import sys

import ccxt
import matplotlib.pyplot as plt
import pandas as pd


def download_ohlcv_from_okx(
    symbol: str = "BTC/USDT",
    timeframe: str = "5m",
    limit: int = 1000,
) -> pd.DataFrame:
    """
    从 OKX 下载 K 线数据，并转换为 pandas DataFrame。

    参数说明：
    symbol: 交易对，例如 BTC/USDT
    timeframe: K 线周期，例如 5m 表示 5 分钟
    limit: 最终想要的数据数量，例如 1000 根
    """

    # OKX 单次 K 线请求可能最多只返回约 300 根。
    # 所以我们分批下载，再合并成最终的 1000 根。
    batch_limit = 300

    # 创建 OKX 交易所对象。
    # enableRateLimit=True 表示让 ccxt 自动控制请求频率，
    # 避免请求太快触发交易所限频。
    exchange = ccxt.okx({"enableRateLimit": True})

    try:
        # 加载交易所市场信息。
        # 这一步可以让 ccxt 知道 OKX 支持哪些交易对、合约、精度等信息。
        exchange.load_markets()

        # 把 5m 这样的周期转换成毫秒。
        # exchange.parse_timeframe("5m") 返回的是秒，所以再乘以 1000。
        timeframe_ms = exchange.parse_timeframe(timeframe) * 1000

        # 估算 1000 根 5 分钟 K 线大约从什么时候开始。
        # 多往前取 2 根作为缓冲，避免最新 K 线尚未完全形成时数量不够。
        since = exchange.milliseconds() - (limit + 2) * timeframe_ms

        # 用列表临时保存每一批下载回来的 K 线。
        ohlcv = []

        # 当数据数量还没有达到 limit 时，就继续分批请求。
        while len(ohlcv) < limit:
            batch = exchange.fetch_ohlcv(
                symbol=symbol,
                timeframe=timeframe,
                since=since,
                limit=batch_limit,
            )

            # 如果交易所没有返回数据，说明继续请求也没有意义，直接退出循环。
            if not batch:
                break

            # 把这一批数据追加到总列表中。
            ohlcv.extend(batch)

            # 下一次从本批最后一根 K 线之后开始，避免重复下载。
            since = batch[-1][0] + 1

            # 如果这一批数量少于 batch_limit，通常表示已经接近最新数据。
            if len(batch) < batch_limit:
                break

    except ccxt.NetworkError as error:
        print(f"网络连接错误，请检查网络后重试：{error}")
        sys.exit(1)

    except ccxt.ExchangeError as error:
        print(f"OKX 返回错误，请检查交易对或参数：{error}")
        sys.exit(1)

    except Exception as error:
        print(f"程序发生未知错误：{error}")
        sys.exit(1)

    # ccxt 返回的 OHLCV 每一行通常包含 6 个字段：
    # timestamp: 开盘时间，Unix 毫秒时间戳
    # open: 开盘价
    # high: 最高价
    # low: 最低价
    # close: 收盘价
    # volume: 成交量
    df = pd.DataFrame(
        ohlcv,
        columns=["timestamp", "open", "high", "low", "close", "volume"],
    )

    # 分批下载时，极少数情况下可能出现重复 K 线。
    # 这里按 timestamp 去重，再按时间升序排列，最后只保留最近 limit 根。
    df = df.drop_duplicates(subset=["timestamp"])
    df = df.sort_values("timestamp")
    df = df.tail(limit)
    df = df.reset_index(drop=True)

    # 把毫秒时间戳转换为 pandas 日期时间格式。
    # utc=True 表示按 UTC 时间解析，避免本地时区造成歧义。
    df["datetime"] = pd.to_datetime(df["timestamp"], unit="ms", utc=True)

    # 调整列顺序，把更容易阅读的 datetime 放到第一列。
    df = df[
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

    return df


def draw_chart(df: pd.DataFrame, output_path: Path) -> None:
    """
    根据 DataFrame 画图，并保存为 PNG 图片。

    图表包含两部分：
    1. BTC 收盘价折线图
    2. BTC 成交量柱状图
    """

    # 设置图表风格，让图表更清晰。
    plt.style.use("seaborn-v0_8-whitegrid")

    # 创建 2 行 1 列的子图。
    # sharex=True 表示上下两张图共用同一个横轴时间。
    fig, (price_ax, volume_ax) = plt.subplots(
        nrows=2,
        ncols=1,
        figsize=(14, 8),
        sharex=True,
        gridspec_kw={"height_ratios": [3, 1]},
    )

    # 第一张图：收盘价折线图。
    price_ax.plot(
        df["datetime"],
        df["close"],
        color="#2563eb",
        linewidth=1.5,
        label="Close Price",
    )
    price_ax.set_title("BTC/USDT 5m Close Price - OKX")
    price_ax.set_ylabel("Price USDT")
    price_ax.legend(loc="upper left")

    # 第二张图：成交量柱状图。
    volume_ax.bar(
        df["datetime"],
        df["volume"],
        color="#16a34a",
        width=0.003,
        label="Volume",
    )
    volume_ax.set_title("Volume")
    volume_ax.set_ylabel("BTC")
    volume_ax.set_xlabel("Time UTC")

    # 自动调整日期显示，避免横轴文字挤在一起。
    fig.autofmt_xdate()

    # 自动调整布局，避免标题、坐标轴文字互相遮挡。
    fig.tight_layout()

    # 保存图表到本地图片。
    fig.savefig(output_path, dpi=150)

    # 尝试弹出图表窗口。
    # 在某些远程环境或无图形界面的环境里，弹窗可能不会出现；
    # 但 PNG 文件一定会保存下来，可以直接打开查看。
    plt.show()


def main() -> None:
    """程序入口函数。"""

    symbol = "BTC/USDT"
    timeframe = "5m"
    limit = 1000

    # 下载数据并保存到 DataFrame。
    df = download_ohlcv_from_okx(symbol=symbol, timeframe=timeframe, limit=limit)

    # 打印数据基本信息，方便确认下载结果。
    print("交易所：OKX")
    print(f"交易对：{symbol}")
    print(f"K 线周期：{timeframe}")
    print(f"成功下载 K 线数量：{len(df)}")
    print()

    # 显示前 5 行数据。
    print("前 5 行数据：")
    print(df.head(5))
    print()

    # 图表保存路径：
    # __file__ 表示当前脚本文件路径。
    # parent 表示当前脚本所在文件夹。
    chart_path = Path(__file__).parent / "btc_usdt_5m_chart.png"

    # 生成图表并保存。
    draw_chart(df=df, output_path=chart_path)

    print(f"图表已保存到：{chart_path}")


if __name__ == "__main__":
    main()
