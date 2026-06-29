from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path
from statistics import mean
from typing import Any

from trading_system.research.database import ResearchDatabase


@dataclass(frozen=True)
class ResearchResult:
    total_trades: int
    strategy_trades: int
    non_strategy_trades: int
    winning_trades: int
    losing_trades: int
    win_rate: float
    average_win: float
    average_loss: float
    profit_factor: float
    common_winner_features: list[str]
    common_loser_features: list[str]
    suggestions: list[dict[str, str]]


class AIResearcher:
    """Rule-based research layer; future LLM output must still go through approval."""

    def __init__(self, database: ResearchDatabase, report_dir: str | Path) -> None:
        self.database = database
        self.report_dir = Path(report_dir)
        self.report_dir.mkdir(parents=True, exist_ok=True)

    def analyze(self) -> ResearchResult:
        trades = self.database.research_trades()
        strategy_trades = [trade for trade in trades if str(trade.get("trade_source") or "") == "strategy"]
        research_trades = strategy_trades or trades
        winners = [trade for trade in research_trades if float(trade["final_pnl"]) > 0]
        losers = [trade for trade in research_trades if float(trade["final_pnl"]) <= 0]
        average_win = mean([float(trade["final_pnl"]) for trade in winners]) if winners else 0.0
        average_loss = mean([float(trade["final_pnl"]) for trade in losers]) if losers else 0.0
        gross_win = sum(float(trade["final_pnl"]) for trade in winners)
        gross_loss = abs(sum(float(trade["final_pnl"]) for trade in losers))
        result = ResearchResult(
            total_trades=len(trades),
            strategy_trades=len(strategy_trades),
            non_strategy_trades=len(trades) - len(strategy_trades),
            winning_trades=len(winners),
            losing_trades=len(losers),
            win_rate=len(winners) / len(research_trades) * 100 if research_trades else 0.0,
            average_win=average_win,
            average_loss=average_loss,
            profit_factor=gross_win / gross_loss if gross_loss else 0.0,
            common_winner_features=self._common_features(winners),
            common_loser_features=self._common_features(losers),
            suggestions=self._suggestions(winners, losers),
        )
        self._persist_suggestions(result.suggestions)
        return result

    def write_reports(self, result: ResearchResult | None = None) -> tuple[Path, Path, Path]:
        result = result or self.analyze()
        research_path = self.report_dir / "Research_Report.md"
        weekly_path = self.report_dir / "Weekly_Report.md"
        suggestion_path = self.report_dir / "Strategy_Suggestion.md"
        body = self._markdown_report(result)
        research_path.write_text(body, encoding="utf-8")
        weekly_path.write_text(body, encoding="utf-8")
        suggestion_path.write_text(self._markdown_suggestions(result), encoding="utf-8")
        return research_path, weekly_path, suggestion_path

    def _common_features(self, trades: list[dict[str, Any]]) -> list[str]:
        if not trades:
            return ["样本不足，暂不能提取稳定共性。"]
        symbols = self._top_values(trades, "symbol")
        directions = self._top_values(trades, "direction")
        avg_holding = mean(float(trade["holding_seconds"]) for trade in trades)
        avg_fee_ratio = mean(
            abs(float(trade["fees"])) / max(abs(float(trade["final_pnl"])), 1e-9)
            for trade in trades
        )
        return [
            f"主要币种：{symbols}",
            f"主要方向：{directions}",
            f"平均持仓：{avg_holding:.1f} 秒",
            f"手续费/收益绝对值均值：{avg_fee_ratio:.2f}",
        ]

    def _suggestions(
        self,
        winners: list[dict[str, Any]],
        losers: list[dict[str, Any]],
    ) -> list[dict[str, str]]:
        suggestions: list[dict[str, str]] = []
        if losers and not winners:
            suggestions.append(
                {
                    "title": "暂停自动放大仓位",
                    "hypothesis": "当前历史样本全部为亏损交易，策略可能在非趋势或执行成本较高环境中入场。",
                    "proposed_change": "新增趋势强度过滤：EMA20/EMA60/EMA120 同向排列且 ATR 百分位高于阈值才允许开仓。",
                    "expected_effect": "减少震荡区间试错交易，提高单笔预期盈亏比。",
                    "risk_note": "过滤过强会降低交易频率，需要回测确认不会错过主要趋势。",
                }
            )
        if losers:
            suggestions.append(
                {
                    "title": "增加成本过滤",
                    "hypothesis": "亏损交易中手续费和滑点对短持仓交易影响明显。",
                    "proposed_change": "当预期止盈空间小于手续费、资金费率和三倍滑点总成本的 5 倍时禁止入场。",
                    "expected_effect": "避免高杠杆下被交易成本侵蚀。",
                    "risk_note": "需要在回测中同时加入真实费率、资金费率和滑点压力测试。",
                }
            )
        if not suggestions:
            suggestions.append(
                {
                    "title": "继续积累样本",
                    "hypothesis": "当前交易样本不足，任何策略修改都可能过拟合。",
                    "proposed_change": "只追加市场快照采集，不修改实盘策略。",
                    "expected_effect": "提高后续研究结论可信度。",
                    "risk_note": "样本不足阶段禁止自动上线策略改动。",
                }
            )
        return suggestions

    def _persist_suggestions(self, suggestions: list[dict[str, str]]) -> None:
        for index, suggestion in enumerate(suggestions, start=1):
            suggestion_id = datetime.now(UTC).strftime(f"suggestion-%Y%m%d-%H%M%S-{index}")
            self.database.save_strategy_suggestion(
                suggestion_id=suggestion_id,
                title=suggestion["title"],
                hypothesis=suggestion["hypothesis"],
                proposed_change=suggestion["proposed_change"],
                expected_effect=suggestion["expected_effect"],
                risk_note=suggestion["risk_note"],
                raw_json=json.dumps(suggestion, ensure_ascii=False),
            )

    def _markdown_report(self, result: ResearchResult) -> str:
        lines = [
            "# AI量化研究报告",
            "",
            f"- 生成时间：{datetime.now().isoformat(timespec='seconds')}",
            f"- 交易样本：{result.total_trades}",
            f"- 策略样本：{result.strategy_trades}",
            f"- 非策略/测试样本：{result.non_strategy_trades}",
            f"- 盈利交易：{result.winning_trades}",
            f"- 亏损交易：{result.losing_trades}",
            f"- 胜率：{result.win_rate:.2f}%",
            f"- 平均盈利：{result.average_win:.4f}",
            f"- 平均亏损：{result.average_loss:.4f}",
            f"- Profit Factor：{result.profit_factor:.2f}",
            "",
            "## 盈利交易共性",
            *[f"- {item}" for item in result.common_winner_features],
            "",
            "## 亏损交易共性",
            *[f"- {item}" for item in result.common_loser_features],
            "",
            "## 安全边界",
            "- AI 只有建议权，所有策略修改必须等待人工批准。",
            "- 研究员会优先分析 trade_source=strategy 的交易；没有策略样本时才退回全量样本，并在报告中标明。",
            "- 本报告不会自动修改任何实盘策略文件。",
        ]
        return "\n".join(lines) + "\n"

    def _markdown_suggestions(self, result: ResearchResult) -> str:
        lines = [
            "# 策略优化建议",
            "",
            "> 状态：全部建议均为 pending_approval，未获人工批准前不得上线。",
            "",
        ]
        for suggestion in result.suggestions:
            lines.extend(
                [
                    f"## {suggestion['title']}",
                    "",
                    f"- 假设：{suggestion['hypothesis']}",
                    f"- 建议修改：{suggestion['proposed_change']}",
                    f"- 预期效果：{suggestion['expected_effect']}",
                    f"- 风险提示：{suggestion['risk_note']}",
                    "",
                ]
            )
        return "\n".join(lines)

    def _top_values(self, trades: list[dict[str, Any]], key: str) -> str:
        counts: dict[str, int] = {}
        for trade in trades:
            value = str(trade.get(key) or "")
            counts[value] = counts.get(value, 0) + 1
        return ", ".join(f"{value}({count})" for value, count in sorted(counts.items(), key=lambda item: item[1], reverse=True))
