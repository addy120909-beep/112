from __future__ import annotations

import argparse
import json
import sys
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from trading_system.execution.okx_client import OKXClient, OKXClientConfig, load_dotenv


def mask(value: str, keep: int = 4) -> str:
    if len(value) <= keep * 2:
        return "*" * len(value)
    return f"{value[:keep]}...{value[-keep:]}"


def first_data(response: dict[str, Any]) -> dict[str, Any]:
    data = response.get("data") or []
    return data[0] if data else {}


def print_json(title: str, payload: Any) -> None:
    print(f"\n=== {title} ===")
    print(json.dumps(payload, ensure_ascii=False, indent=2))


def summarize_account(
    balance_response: dict[str, Any],
    position_response: dict[str, Any],
    ticker_response: dict[str, Any],
    candles_response: dict[str, Any],
) -> None:
    balance = first_data(balance_response)
    ticker = first_data(ticker_response)
    details = balance.get("details", [])
    usdt = next((item for item in details if item.get("ccy") == "USDT"), {})
    positions = position_response.get("data", [])
    candles = candles_response.get("data", [])

    summary = {
        "timestamp": datetime.now(UTC).isoformat(timespec="seconds"),
        "total_equity_usd": balance.get("totalEq", ""),
        "usdt_available": usdt.get("availBal", ""),
        "usdt_equity": usdt.get("eq", ""),
        "btc_last_price": ticker.get("last", ""),
        "btc_bid": ticker.get("bidPx", ""),
        "btc_ask": ticker.get("askPx", ""),
        "open_positions_count": len(positions),
        "recent_candles_count": len(candles),
    }
    print_json("账户状态摘要", summary)
    print_json("当前持仓", positions)
    if candles:
        latest = candles[0]
        print_json(
            "最新K线",
            {
                "ts": latest[0],
                "open": latest[1],
                "high": latest[2],
                "low": latest[3],
                "close": latest[4],
                "volume": latest[5],
            },
        )


def min_order_size(instrument_response: dict[str, Any]) -> str:
    instrument = first_data(instrument_response)
    min_size = instrument.get("minSz") or instrument.get("lotSz") or "1"
    return str(min_size)


def run_complete_demo_flow(
    client: OKXClient,
    inst_id: str,
    leverage: str,
    size: str,
    hold_seconds: float,
) -> None:
    client_order_id = f"codex{int(time.time())}"

    print_json(
        "设置杠杆",
        client.set_leverage(inst_id=inst_id, leverage=leverage, margin_mode="isolated"),
    )

    entry = client.place_order(
        inst_id=inst_id,
        side="buy",
        size=size,
        order_type="market",
        margin_mode="isolated",
        client_order_id=client_order_id,
    )
    print_json("模拟盘开仓订单", entry)

    time.sleep(max(hold_seconds, 0.0))
    print_json("开仓后持仓", client.get_positions(inst_id=inst_id))

    close = client.place_order(
        inst_id=inst_id,
        side="sell",
        size=size,
        order_type="market",
        margin_mode="isolated",
        client_order_id=f"{client_order_id}c",
        reduce_only=True,
    )
    print_json("模拟盘平仓订单", close)
    time.sleep(1)
    print_json("平仓后持仓", client.get_positions(inst_id=inst_id))


def main() -> None:
    parser = argparse.ArgumentParser(description="OKX simulated trading smoke test.")
    parser.add_argument("--inst-id", default="BTC-USDT-SWAP")
    parser.add_argument("--bar", default="5m")
    parser.add_argument("--limit", type=int, default=20)
    parser.add_argument("--leverage", default="10")
    parser.add_argument("--size", default="")
    parser.add_argument("--hold-seconds", type=float, default=2.0)
    parser.add_argument(
        "--execute-demo-order",
        action="store_true",
        help="Actually place and close a tiny order on OKX simulated trading.",
    )
    args = parser.parse_args()

    load_dotenv(ROOT / ".env")
    config = OKXClientConfig.from_env()
    client = OKXClient(config=config)

    print_json(
        "连接模式",
        {
            "base_url": config.base_url,
            "simulated_trading": config.simulated_trading,
            "api_key": mask(__import__("os").getenv("OKX_API_KEY", "")),
        },
    )

    instrument = client.get_instrument(args.inst_id)
    balance = client.get_balance("USDT")
    positions = client.get_positions(inst_id=args.inst_id)
    ticker = client.get_ticker(args.inst_id)
    candles = client.get_candles(args.inst_id, bar=args.bar, limit=args.limit)

    summarize_account(
        balance_response=balance,
        position_response=positions,
        ticker_response=ticker,
        candles_response=candles,
    )

    size = args.size or min_order_size(instrument)
    preview = {
        "instId": args.inst_id,
        "tdMode": "isolated",
        "lever": args.leverage,
        "entry": {"side": "buy", "ordType": "market", "sz": size},
        "exit": {"side": "sell", "ordType": "market", "sz": size, "reduceOnly": True},
    }
    print_json("交易流程预演", preview)

    if not config.simulated_trading:
        raise SystemExit("Refusing to run this script unless OKX_SIMULATED_TRADING=1.")

    if args.execute_demo_order:
        run_complete_demo_flow(
            client=client,
            inst_id=args.inst_id,
            leverage=args.leverage,
            size=size,
            hold_seconds=args.hold_seconds,
        )
    else:
        print("\n未传入 --execute-demo-order：已完成余额/持仓/价格/K线查询和交易流程预演。")


if __name__ == "__main__":
    main()

