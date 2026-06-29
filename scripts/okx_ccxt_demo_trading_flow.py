from __future__ import annotations

import argparse
import json
import os
import sys
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from trading_system.execution.okx_client import load_dotenv


def print_json(title: str, payload: Any) -> None:
    print(f"\n=== {title} ===")
    print(json.dumps(payload, ensure_ascii=False, indent=2, default=str))


def mask(value: str, keep: int = 4) -> str:
    if len(value) <= keep * 2:
        return "*" * len(value)
    return f"{value[:keep]}...{value[-keep:]}"


def make_exchange() -> Any:
    try:
        import ccxt  # type: ignore
    except ImportError as exc:
        raise SystemExit("ccxt is required. Install with: pip install ccxt") from exc

    api_key = os.getenv("OKX_API_KEY", "").strip()
    secret_key = os.getenv("OKX_SECRET_KEY", "").strip()
    passphrase = os.getenv("OKX_PASSPHRASE", "").strip()
    if not api_key or not secret_key or not passphrase:
        raise SystemExit(
            "Missing credentials. Set OKX_API_KEY, OKX_SECRET_KEY, and OKX_PASSPHRASE."
        )

    simulated = os.getenv("OKX_SIMULATED_TRADING", "1").strip() != "0"
    exchange = ccxt.okx(
        {
            "apiKey": api_key,
            "secret": secret_key,
            "password": passphrase,
            "enableRateLimit": True,
            "options": {"defaultType": "swap"},
            "headers": {"x-simulated-trading": "1"} if simulated else {},
        }
    )
    exchange.verbose = False
    print_json(
        "连接模式",
        {
            "adapter": "ccxt.okx",
            "simulated_trading": simulated,
            "api_key": mask(api_key),
        },
    )
    return exchange


def account_status(exchange: Any, symbol: str, timeframe: str, limit: int) -> dict[str, Any]:
    inst_id = symbol_to_inst_id(symbol)
    ticker = exchange.publicGetMarketTicker({"instId": inst_id})
    candles = exchange.publicGetMarketCandles(
        {"instId": inst_id, "bar": timeframe, "limit": str(limit)}
    )
    balance = exchange.privateGetAccountBalance({"ccy": "USDT"})
    positions = exchange.privateGetAccountPositions(
        {"instType": "SWAP", "instId": inst_id}
    )
    balance_data = (balance.get("data") or [{}])[0]
    usdt = next(
        (
            item
            for item in balance_data.get("details", [])
            if item.get("ccy") == "USDT"
        ),
        {},
    )
    ticker_data = (ticker.get("data") or [{}])[0]
    candle_data = candles.get("data", [])
    position_data = positions.get("data", [])
    summary = {
        "timestamp": datetime.now(UTC).isoformat(timespec="seconds"),
        "symbol": symbol,
        "btc_last": ticker_data.get("last"),
        "total_equity_usd": balance_data.get("totalEq"),
        "usdt_total": usdt.get("total"),
        "usdt_free": usdt.get("availBal"),
        "positions_count": len(position_data),
        "candles_count": len(candle_data),
    }
    print_json("账户状态摘要", summary)
    print_json(
        "持仓",
        [
            {
                "instId": item.get("instId"),
                "posSide": item.get("posSide"),
                "pos": item.get("pos"),
                "avgPx": item.get("avgPx"),
                "lever": item.get("lever"),
                "upl": item.get("upl"),
            }
            for item in position_data
        ],
    )
    if candle_data:
        print_json("最新K线", candle_data[0])
    return summary


def run_order_flow(exchange: Any, symbol: str, size: float, leverage: int, hold_seconds: float) -> None:
    inst_id = symbol_to_inst_id(symbol)
    pos_mode = account_position_mode(exchange)
    pos_side = "long" if pos_mode == "long_short_mode" else None
    leverage_payload = {"instId": inst_id, "lever": str(leverage), "mgnMode": "isolated"}
    if pos_side:
        leverage_payload["posSide"] = pos_side
    leverage_result = exchange.privatePostAccountSetLeverage(
        leverage_payload
    )
    print_json("设置杠杆", leverage_result)

    entry_payload = {
        "instId": inst_id,
        "tdMode": "isolated",
        "side": "buy",
        "ordType": "market",
        "sz": str(size),
        "clOrdId": f"codex{int(time.time())}",
    }
    if pos_side:
        entry_payload["posSide"] = pos_side
    entry = exchange.privatePostTradeOrder(entry_payload)
    print_json("模拟盘开仓订单", entry)
    time.sleep(max(hold_seconds, 0.0))

    positions = exchange.privateGetAccountPositions({"instType": "SWAP", "instId": inst_id})
    print_json("开仓后持仓", positions)

    close_payload = {
        "instId": inst_id,
        "tdMode": "isolated",
        "side": "sell",
        "ordType": "market",
        "sz": str(size),
        "reduceOnly": "true",
        "clOrdId": f"codex{int(time.time())}c",
    }
    if pos_side:
        close_payload["posSide"] = pos_side
    close = exchange.privatePostTradeOrder(close_payload)
    print_json("模拟盘平仓订单", close)
    time.sleep(1)
    print_json(
        "平仓后持仓",
        exchange.privateGetAccountPositions({"instType": "SWAP", "instId": inst_id}),
    )


def symbol_to_inst_id(symbol: str) -> str:
    if symbol.endswith(":USDT"):
        base_quote = symbol.removesuffix(":USDT")
        return base_quote.replace("/", "-") + "-SWAP"
    return symbol.replace("/", "-")


def account_position_mode(exchange: Any) -> str:
    config = exchange.privateGetAccountConfig()
    data = config.get("data") or [{}]
    return data[0].get("posMode", "net_mode")


def main() -> None:
    parser = argparse.ArgumentParser(description="OKX simulated trading flow using ccxt.")
    parser.add_argument("--symbol", default="BTC/USDT:USDT")
    parser.add_argument("--timeframe", default="5m")
    parser.add_argument("--limit", type=int, default=20)
    parser.add_argument("--size", type=float, default=1.0)
    parser.add_argument("--leverage", type=int, default=10)
    parser.add_argument("--hold-seconds", type=float, default=2.0)
    parser.add_argument("--execute-demo-order", action="store_true")
    args = parser.parse_args()

    load_dotenv(ROOT / ".env")
    exchange = make_exchange()
    account_status(exchange, args.symbol, args.timeframe, args.limit)
    print_json(
        "交易流程预演",
        {
            "symbol": args.symbol,
            "entry": {"side": "buy", "type": "market", "amount": args.size},
            "exit": {
                "side": "sell",
                "type": "market",
                "amount": args.size,
                "reduceOnly": True,
            },
        },
    )
    if args.execute_demo_order:
        if os.getenv("OKX_SIMULATED_TRADING", "1").strip() == "0":
            raise SystemExit("Refusing to execute unless OKX_SIMULATED_TRADING=1.")
        run_order_flow(exchange, args.symbol, args.size, args.leverage, args.hold_seconds)
    else:
        print("\n未传入 --execute-demo-order：只查询账户/行情并打印交易流程预演。")


if __name__ == "__main__":
    main()
