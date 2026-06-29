from __future__ import annotations

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from scripts.run_okx_demo_autotrader_3d import OKXDemoAutoTrader, parse_args
from trading_system.execution.okx_client import load_dotenv
from trading_system.live.performance_analysis import PerformanceAnalyzer
from trading_system.live.trade_journal import TradeJournal


def assert_production_enabled() -> None:
    if os.getenv("OKX_SIMULATED_TRADING", "1").strip() != "0":
        raise RuntimeError("Production模式要求 OKX_SIMULATED_TRADING=0。")
    if os.getenv("OKX_PRODUCTION_CONFIRM", "").strip() != "YES":
        raise RuntimeError("Production模式要求 OKX_PRODUCTION_CONFIRM=YES。")
    missing = [
        name
        for name in ["OKX_API_KEY", "OKX_SECRET_KEY", "OKX_PASSPHRASE"]
        if not os.getenv(name, "").strip()
    ]
    if missing:
        raise RuntimeError(f"缺少OKX实盘凭证：{', '.join(missing)}")


def main() -> None:
    load_dotenv(ROOT / ".env")
    args = parse_args()
    args.log_dir = ROOT / "策略交易日志"
    journal = TradeJournal(args.log_dir)
    try:
        assert_production_enabled()
    except RuntimeError as exc:
        journal.event("production_start_blocked", error=str(exc))
        analyzer = PerformanceAnalyzer(journal)
        analyzer.analyze()
        print(f"Production启动被阻止：{exc}")
        raise SystemExit(2) from exc

    args.simulated_trading = False
    trader = OKXDemoAutoTrader(args)
    journal.event("production_started")
    trader.run()
    PerformanceAnalyzer(trader.journal).analyze()


if __name__ == "__main__":
    main()
