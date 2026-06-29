from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from trading_system.execution.okx_client import OKXClient, OKXClientConfig, load_dotenv


def main() -> None:
    load_dotenv(ROOT / ".env")
    client = OKXClient(
        config=OKXClientConfig(
            simulated_trading=True,
            timeout=10,
            max_retries=1,
        )
    )
    balance = client.get_balance("USDT")
    positions = client.get_positions(inst_type="SWAP")
    ticker = client.get_ticker("BTC-USDT-SWAP")
    balance_data = (balance.get("data") or [{}])[0]
    ticker_data = (ticker.get("data") or [{}])[0]
    print(
        json.dumps(
            {
                "balance_code": balance.get("code"),
                "positions_code": positions.get("code"),
                "ticker_code": ticker.get("code"),
                "totalEq": balance_data.get("totalEq"),
                "positions_count": len(positions.get("data") or []),
                "btc_last": ticker_data.get("last"),
            },
            ensure_ascii=False,
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
