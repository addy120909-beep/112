from __future__ import annotations

from pathlib import Path
from typing import Iterable

import pandas as pd

REQUIRED_CANDLE_COLUMNS = ["datetime", "open", "high", "low", "close", "volume"]


def normalize_ohlcv(
    data: pd.DataFrame | Iterable[Iterable[float]],
    symbol: str,
) -> pd.DataFrame:
    """Normalize OKX/ccxt OHLCV data into the framework candle schema."""

    if not isinstance(data, pd.DataFrame):
        data = pd.DataFrame(
            data,
            columns=["timestamp", "open", "high", "low", "close", "volume"],
        )

    df = data.copy()
    if "datetime" not in df.columns:
        if "timestamp" not in df.columns:
            raise ValueError("OHLCV data must contain either datetime or timestamp.")
        df["datetime"] = pd.to_datetime(df["timestamp"], unit="ms", utc=True)
    else:
        df["datetime"] = pd.to_datetime(df["datetime"], utc=True)

    if "timestamp" not in df.columns:
        df["timestamp"] = df["datetime"].astype("int64") // 1_000_000

    missing = [column for column in REQUIRED_CANDLE_COLUMNS if column not in df.columns]
    if missing:
        raise ValueError(f"OHLCV data missing columns: {missing}")

    for column in ["open", "high", "low", "close", "volume"]:
        df[column] = pd.to_numeric(df[column], errors="raise")

    df["symbol"] = symbol
    if "funding_rate" not in df.columns:
        df["funding_rate"] = 0.0
    else:
        df["funding_rate"] = pd.to_numeric(df["funding_rate"], errors="coerce").fillna(0.0)

    df = df.drop_duplicates(subset=["datetime"])
    df = df.sort_values("datetime").reset_index(drop=True)
    return df[
        [
            "datetime",
            "timestamp",
            "symbol",
            "open",
            "high",
            "low",
            "close",
            "volume",
            "funding_rate",
        ]
    ]


def load_okx_ohlcv_csv(path: str | Path, symbol: str) -> pd.DataFrame:
    """Load OKX/ccxt-compatible OHLCV CSV data."""

    return normalize_ohlcv(pd.read_csv(path), symbol=symbol)


def load_okx_funding_csv(path: str | Path) -> pd.DataFrame:
    """Load funding events with datetime/timestamp and funding_rate columns."""

    funding = pd.read_csv(path)
    if "datetime" not in funding.columns:
        if "timestamp" not in funding.columns:
            raise ValueError("Funding CSV must contain datetime or timestamp.")
        funding["datetime"] = pd.to_datetime(funding["timestamp"], unit="ms", utc=True)
    else:
        funding["datetime"] = pd.to_datetime(funding["datetime"], utc=True)
    funding["funding_rate"] = pd.to_numeric(funding["funding_rate"], errors="raise")
    return funding[["datetime", "funding_rate"]].sort_values("datetime")


def attach_funding_rates(candles: pd.DataFrame, funding: pd.DataFrame) -> pd.DataFrame:
    """Attach sparse funding events to candle rows by exact timestamp."""

    result = candles.copy()
    result["funding_rate"] = 0.0
    event_rates = funding.set_index("datetime")["funding_rate"]
    matched = result["datetime"].map(event_rates)
    result.loc[matched.notna(), "funding_rate"] = matched[matched.notna()].astype(float)
    return result


def fetch_okx_ohlcv_ccxt(
    symbol: str,
    timeframe: str,
    since: int | None = None,
    limit: int = 300,
    market_type: str = "swap",
) -> pd.DataFrame:
    """Fetch OKX OHLCV data through ccxt when the optional dependency is installed."""

    try:
        import ccxt  # type: ignore
    except ImportError as exc:
        raise RuntimeError("Install the optional dependency with: pip install .[okx]") from exc

    exchange = ccxt.okx(
        {
            "enableRateLimit": True,
            "options": {"defaultType": market_type},
        }
    )
    exchange.load_markets()
    rows = exchange.fetch_ohlcv(symbol, timeframe=timeframe, since=since, limit=limit)
    return normalize_ohlcv(rows, symbol=symbol)
