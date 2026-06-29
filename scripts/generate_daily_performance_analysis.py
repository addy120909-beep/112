from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from trading_system.live.performance_analysis import PerformanceAnalyzer
from trading_system.live.trade_journal import TradeJournal


def main() -> None:
    journal = TradeJournal(ROOT / "策略交易日志")
    report = PerformanceAnalyzer(journal).analyze()
    print(f"已生成交易表现分析：{report.report_date}")


if __name__ == "__main__":
    main()
