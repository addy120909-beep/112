from __future__ import annotations

import pandas as pd


def ema(series: pd.Series, period: int) -> pd.Series:
    return series.ewm(span=period, adjust=False).mean()


def true_range(df: pd.DataFrame) -> pd.Series:
    high_low = df["high"] - df["low"]
    high_close = (df["high"] - df["close"].shift(1)).abs()
    low_close = (df["low"] - df["close"].shift(1)).abs()
    return pd.concat([high_low, high_close, low_close], axis=1).max(axis=1)


def atr(df: pd.DataFrame, period: int) -> pd.Series:
    return true_range(df).rolling(window=period, min_periods=period).mean()


def donchian_high(df: pd.DataFrame, period: int) -> pd.Series:
    return df["high"].rolling(window=period, min_periods=period).max()


def donchian_low(df: pd.DataFrame, period: int) -> pd.Series:
    return df["low"].rolling(window=period, min_periods=period).min()

