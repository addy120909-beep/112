from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from trading_system.execution.okx_client import load_dotenv
from trading_system.research.okx_history_collector import OKXHistoryCollector


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="采集 OKX 历史交易数据，构建 AI 量化研究数据库。")
    parser.add_argument(
        "--db-path",
        type=Path,
        default=ROOT / "策略交易日志" / "trade_memory.db",
        help="研究交易数据库路径，默认写入 策略交易日志/trade_memory.db。",
    )
    parser.add_argument(
        "--symbols",
        nargs="+",
        default=["BTC-USDT-SWAP", "ETH-USDT-SWAP"],
        help="要采集的合约，默认 BTC/ETH 永续。",
    )
    parser.add_argument("--max-pages", type=int, default=20, help="每类接口最多分页次数。")
    parser.add_argument("--no-archive", action="store_true", help="不读取归档历史接口。")
    parser.add_argument("--env", type=Path, default=ROOT / ".env", help="本地环境变量文件。")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    load_dotenv(args.env)
    collector = OKXHistoryCollector.from_env(
        db_path=args.db_path,
        symbols=args.symbols,
    )
    summary = collector.collect_all(
        max_pages=args.max_pages,
        include_archive=not args.no_archive,
    )
    print(
        json.dumps(
            {
                "状态": summary.status,
                "运行ID": summary.run_id,
                "采集原始记录数": summary.records_collected,
                "写入研究交易数": summary.research_trades_written,
                "数据库": str(args.db_path),
                "警告": list(summary.warnings),
                "错误": summary.error,
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0 if summary.status in {"ok", "partial"} else 1


if __name__ == "__main__":
    raise SystemExit(main())
