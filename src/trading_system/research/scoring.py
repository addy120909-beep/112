from __future__ import annotations

from dataclasses import asdict, dataclass
from datetime import datetime
from statistics import mean
from typing import Any


@dataclass(frozen=True)
class ResearchScore:
    score: int
    decision: str
    reason: str
    total_trades: int
    strategy_trades: int
    wins: int
    losses: int
    win_rate: float
    cumulative_pnl: float
    profit_factor: float
    average_win: float
    average_loss: float
    max_consecutive_losses: int
    sample_status: str

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


class ResearchScorer:
    """Score simulated trading performance before any live-trading approval."""

    def score(self, trades: list[dict[str, Any]], start_at: str | None = None) -> ResearchScore:
        selected = self._filter_by_start(trades, start_at)
        strategy_trades = [
            trade for trade in selected if str(trade.get("trade_source") or "") == "strategy"
        ]
        research_trades = strategy_trades
        sample_status = "strategy_only"
        if not research_trades:
            research_trades = selected
            sample_status = "no_strategy_sample_fallback_all"

        pnl_values = [float(trade.get("final_pnl") or 0.0) for trade in research_trades]
        wins = [pnl for pnl in pnl_values if pnl > 0]
        losses = [pnl for pnl in pnl_values if pnl < 0]
        cumulative_pnl = sum(pnl_values)
        gross_profit = sum(wins)
        gross_loss = abs(sum(losses))
        win_rate = len(wins) / len(pnl_values) * 100 if pnl_values else 0.0
        profit_factor = gross_profit / gross_loss if gross_loss else gross_profit
        average_win = mean(wins) if wins else 0.0
        average_loss = mean(losses) if losses else 0.0
        max_consecutive_losses = self._max_consecutive_losses(pnl_values)
        score = self._score(
            total_trades=len(pnl_values),
            strategy_trades=len(strategy_trades),
            cumulative_pnl=cumulative_pnl,
            win_rate=win_rate,
            profit_factor=profit_factor,
            max_consecutive_losses=max_consecutive_losses,
        )
        decision, reason = self._decision(
            score=score,
            total_trades=len(pnl_values),
            strategy_trades=len(strategy_trades),
            cumulative_pnl=cumulative_pnl,
            profit_factor=profit_factor,
            max_consecutive_losses=max_consecutive_losses,
            sample_status=sample_status,
        )
        return ResearchScore(
            score=score,
            decision=decision,
            reason=reason,
            total_trades=len(pnl_values),
            strategy_trades=len(strategy_trades),
            wins=len(wins),
            losses=len(losses),
            win_rate=win_rate,
            cumulative_pnl=cumulative_pnl,
            profit_factor=profit_factor,
            average_win=average_win,
            average_loss=average_loss,
            max_consecutive_losses=max_consecutive_losses,
            sample_status=sample_status,
        )

    def _filter_by_start(self, trades: list[dict[str, Any]], start_at: str | None) -> list[dict[str, Any]]:
        if not start_at:
            return trades
        start = self._parse_time(start_at)
        if start is None:
            return trades
        result = []
        for trade in trades:
            opened = self._parse_time(str(trade.get("opened_at") or ""))
            if opened is None or opened >= start:
                result.append(trade)
        return result

    def _score(
        self,
        total_trades: int,
        strategy_trades: int,
        cumulative_pnl: float,
        win_rate: float,
        profit_factor: float,
        max_consecutive_losses: int,
    ) -> int:
        score = 0
        if strategy_trades >= 20:
            score += 25
        elif strategy_trades >= 10:
            score += 18
        elif strategy_trades >= 3:
            score += 10
        elif total_trades:
            score += 3

        if cumulative_pnl > 0:
            score += 25
        elif cumulative_pnl > -1:
            score += 8

        if profit_factor >= 2.0:
            score += 20
        elif profit_factor >= 1.5:
            score += 15
        elif profit_factor >= 1.1:
            score += 8

        if win_rate >= 55:
            score += 15
        elif win_rate >= 45:
            score += 10
        elif win_rate >= 35:
            score += 5

        if max_consecutive_losses <= 2 and total_trades:
            score += 15
        elif max_consecutive_losses <= 4 and total_trades:
            score += 8
        return max(0, min(100, score))

    def _decision(
        self,
        score: int,
        total_trades: int,
        strategy_trades: int,
        cumulative_pnl: float,
        profit_factor: float,
        max_consecutive_losses: int,
        sample_status: str,
    ) -> tuple[str, str]:
        if strategy_trades < 10:
            return (
                "继续模拟",
                "策略样本不足，禁止接入实盘；至少需要 10 笔 strategy 样本，最好 20 笔以上。",
            )
        if cumulative_pnl <= 0:
            return "继续改进", "两天累计收益未转正，不接入实盘。"
        if profit_factor < 1.5:
            return "继续改进", "Profit Factor 低于 1.5，盈亏质量不足。"
        if max_consecutive_losses >= 4:
            return "继续改进", "最大连续亏损次数偏高，需要强化风控。"
        if score >= 80 and sample_status == "strategy_only":
            return "可申请小资金实盘", "满足初步实盘观察条件，但仍需要人工批准和小仓位灰度。"
        return "继续模拟", "评分未达到 80 分，继续观察或优化。"

    def _max_consecutive_losses(self, pnl_values: list[float]) -> int:
        current = 0
        max_seen = 0
        for pnl in pnl_values:
            if pnl < 0:
                current += 1
                max_seen = max(max_seen, current)
            else:
                current = 0
        return max_seen

    def _parse_time(self, value: str) -> datetime | None:
        if not value:
            return None
        try:
            return datetime.fromisoformat(value.replace("Z", "+00:00")).replace(tzinfo=None)
        except ValueError:
            return None
