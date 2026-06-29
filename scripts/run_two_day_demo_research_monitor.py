from __future__ import annotations

import argparse
import json
import sys
import time
from dataclasses import asdict
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from trading_system.execution.okx_client import load_dotenv
from trading_system.research.database import MarketSnapshotDatabase, ResearchDatabase
from trading_system.research.okx_history_collector import OKXHistoryCollector
from trading_system.research.researcher import AIResearcher
from trading_system.research.scoring import ResearchScore, ResearchScorer


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="两天 OKX 模拟交易研究监控器。")
    parser.add_argument("--duration-seconds", type=int, default=2 * 24 * 3600)
    parser.add_argument("--interval-seconds", type=int, default=30 * 60)
    parser.add_argument("--collector-pages", type=int, default=3)
    parser.add_argument("--db-path", type=Path, default=ROOT / "策略交易日志" / "trade_memory.db")
    parser.add_argument("--market-db-path", type=Path, default=ROOT / "策略交易日志" / "market_snapshot.db")
    parser.add_argument("--report-dir", type=Path, default=ROOT / "策略交易日志" / "research_reports")
    parser.add_argument("--state-path", type=Path, default=ROOT / "runtime" / "two_day_research_monitor.json")
    parser.add_argument("--env", type=Path, default=ROOT / ".env")
    return parser.parse_args()


class TwoDayResearchMonitor:
    def __init__(self, args: argparse.Namespace) -> None:
        self.args = args
        self.args.state_path.parent.mkdir(parents=True, exist_ok=True)
        self.args.report_dir.mkdir(parents=True, exist_ok=True)
        load_dotenv(args.env)
        self.database = ResearchDatabase(args.db_path)
        MarketSnapshotDatabase(args.market_db_path)
        self.collector = OKXHistoryCollector(database=self.database)
        self.researcher = AIResearcher(database=self.database, report_dir=args.report_dir)
        self.scorer = ResearchScorer()
        self.state = self._load_or_create_state()

    def run(self) -> None:
        self._write_event("monitor_started", self.state)
        while datetime.now() < datetime.fromisoformat(self.state["deadline_at"]):
            self.run_once()
            time.sleep(max(5, self.args.interval_seconds))
        self.run_once(final=True)
        self._write_event("monitor_finished", self.state)

    def run_once(self, final: bool = False) -> None:
        collected: dict[str, Any]
        try:
            summary = self.collector.collect_all(
                max_pages=self.args.collector_pages,
                include_archive=True,
            )
            collected = asdict(summary)
        except Exception as exc:
            collected = {"status": "error", "error": str(exc)}

        result = self.researcher.analyze()
        report_paths = self.researcher.write_reports(result)
        score = self.scorer.score(self.database.research_trades(), start_at=self.state["started_at"])
        self._write_score_report(score, collected, final=final)
        self.state.update(
            {
                "last_update": datetime.now().isoformat(timespec="seconds"),
                "last_collection": collected,
                "last_score": score.to_dict(),
                "report_paths": [str(path) for path in report_paths],
            }
        )
        self._save_state()
        self._write_event("monitor_tick", self.state)

    def _load_or_create_state(self) -> dict[str, Any]:
        if self.args.state_path.exists():
            return json.loads(self.args.state_path.read_text(encoding="utf-8"))
        started_at = datetime.now()
        state = {
            "started_at": started_at.isoformat(timespec="seconds"),
            "deadline_at": (started_at + timedelta(seconds=self.args.duration_seconds)).isoformat(timespec="seconds"),
            "last_update": "",
            "last_collection": {},
            "last_score": {},
            "report_paths": [],
        }
        self.args.state_path.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")
        return state

    def _save_state(self) -> None:
        self.args.state_path.write_text(json.dumps(self.state, ensure_ascii=False, indent=2), encoding="utf-8")

    def _write_score_report(self, score: ResearchScore, collection: dict[str, Any], final: bool) -> None:
        path = self.args.report_dir / ("Two_Day_Final_Score.md" if final else "Two_Day_Live_Score.md")
        lines = [
            "# 两天模拟交易研究评分",
            "",
            f"- 生成时间：{datetime.now().isoformat(timespec='seconds')}",
            f"- 监控开始：{self.state['started_at']}",
            f"- 监控结束：{self.state['deadline_at']}",
            f"- 当前阶段：{'最终评分' if final else '运行中评分'}",
            "",
            "## 评分",
            "",
            f"- 总分：{score.score}/100",
            f"- 决策：{score.decision}",
            f"- 原因：{score.reason}",
            f"- 样本状态：{score.sample_status}",
            "",
            "## 交易统计",
            "",
            f"- 总交易样本：{score.total_trades}",
            f"- 策略样本：{score.strategy_trades}",
            f"- 盈利笔数：{score.wins}",
            f"- 亏损笔数：{score.losses}",
            f"- 胜率：{score.win_rate:.2f}%",
            f"- 累计收益：{score.cumulative_pnl:.4f} USDT",
            f"- Profit Factor：{score.profit_factor:.2f}",
            f"- 平均盈利：{score.average_win:.4f}",
            f"- 平均亏损：{score.average_loss:.4f}",
            f"- 最大连续亏损：{score.max_consecutive_losses}",
            "",
            "## 采集状态",
            "",
            f"- 状态：{collection.get('status', '')}",
            f"- 原始记录数：{collection.get('records_collected', '')}",
            f"- 研究交易写入数：{collection.get('research_trades_written', '')}",
            f"- 警告：{collection.get('warnings', [])}",
            "",
            "## 实盘边界",
            "",
            "- 本监控器不会自动接入实盘。",
            "- 是否接入实盘必须由人工批准。",
            "- 低于 80 分、策略样本少于 10 笔、累计收益未转正或 Profit Factor 低于 1.5，一律继续模拟或改进。",
        ]
        path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    def _write_event(self, event: str, payload: dict[str, Any]) -> None:
        path = self.args.report_dir / "two_day_monitor_events.jsonl"
        record = {"ts": datetime.now().isoformat(timespec="seconds"), "event": event, **payload}
        with path.open("a", encoding="utf-8") as file:
            file.write(json.dumps(record, ensure_ascii=False, default=str) + "\n")


def main() -> int:
    args = parse_args()
    monitor = TwoDayResearchMonitor(args)
    monitor.run()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
