from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import pandas as pd

ROOT = Path(__file__).resolve().parents[4]
DATA_DIR = ROOT / "data" / "okx"


def load_market(symbol: str, limit: int = 180) -> pd.DataFrame:
    filename = "BTC_USDT_USDT_4h.csv" if symbol == "BTC" else "ETH_USDT_USDT_4h.csv"
    path = DATA_DIR / filename
    if not path.exists():
        return pd.DataFrame(columns=["datetime", "open", "high", "low", "close", "volume"])
    data = pd.read_csv(path).tail(limit).copy()
    data["datetime"] = pd.to_datetime(data["datetime"], utc=True)
    return add_indicators(data)


def add_indicators(data: pd.DataFrame) -> pd.DataFrame:
    result = data.copy()
    result["ema20"] = result["close"].ewm(span=20, adjust=False).mean()
    result["ema60"] = result["close"].ewm(span=60, adjust=False).mean()
    delta = result["close"].diff()
    gain = delta.clip(lower=0).rolling(14).mean()
    loss = (-delta.clip(upper=0)).rolling(14).mean()
    rs = gain / loss
    result["rsi"] = 100 - (100 / (1 + rs))
    high_low = result["high"] - result["low"]
    high_close = (result["high"] - result["close"].shift()).abs()
    low_close = (result["low"] - result["close"].shift()).abs()
    result["atr"] = pd.concat([high_low, high_close, low_close], axis=1).max(axis=1).rolling(14).mean()
    return result


def load_runtime_state(path: Path | None = None) -> dict[str, Any]:
    state_path = path or (ROOT / "runtime" / "okx_execution_verifier" / "state.json")
    if not state_path.exists():
        return {}
    return json.loads(state_path.read_text(encoding="utf-8"))

