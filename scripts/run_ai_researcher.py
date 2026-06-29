from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from trading_system.research.database import MarketSnapshotDatabase, ResearchDatabase
from trading_system.research.researcher import AIResearcher


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="运行 AI 量化研究员，生成研究报告和待审批策略建议。")
    parser.add_argument("--db-path", type=Path, default=ROOT / "策略交易日志" / "trade_memory.db")
    parser.add_argument("--market-db-path", type=Path, default=ROOT / "策略交易日志" / "market_snapshot.db")
    parser.add_argument("--report-dir", type=Path, default=ROOT / "策略交易日志" / "research_reports")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    database = ResearchDatabase(args.db_path)
    MarketSnapshotDatabase(args.market_db_path)
    researcher = AIResearcher(database=database, report_dir=args.report_dir)
    result = researcher.analyze()
    report_paths = researcher.write_reports(result)
    print(
        json.dumps(
            {
                "状态": "ok",
                "交易样本": result.total_trades,
                "胜率": result.win_rate,
                "建议数": len(result.suggestions),
                "报告文件": [str(path) for path in report_paths],
                "市场快照库": str(args.market_db_path),
                "安全边界": "AI只有建议权，所有升级必须人工批准。",
            },
            ensure_ascii=False,
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
