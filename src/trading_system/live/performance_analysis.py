from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from datetime import date, datetime
from pathlib import Path

from trading_system.live.trade_journal import TradeJournal, TradingStats


@dataclass(frozen=True)
class AnalysisResult:
    report_date: str
    anomalies: list[str]
    optimization_suggestions: list[str]
    bug_fix_proposals: list[str]
    stats: TradingStats


class PerformanceAnalyzer:
    def __init__(
        self,
        journal: TradeJournal,
        max_drawdown_alert_pct: float = 10.0,
        consecutive_loss_alert: int = 3,
        fee_ratio_alert_pct: float = 20.0,
        funding_ratio_alert_pct: float = 15.0,
    ) -> None:
        self.journal = journal
        self.max_drawdown_alert_pct = max_drawdown_alert_pct
        self.consecutive_loss_alert = consecutive_loss_alert
        self.fee_ratio_alert_pct = fee_ratio_alert_pct
        self.funding_ratio_alert_pct = funding_ratio_alert_pct

    def analyze(self, report_date: date | None = None) -> AnalysisResult:
        report_date = report_date or datetime.now().date()
        stats = self.journal.stats()
        anomalies = self._detect_anomalies(stats)
        suggestions = self._optimization_suggestions(stats, anomalies)
        bug_fix_proposals = self._bug_fix_proposals(anomalies)
        result = AnalysisResult(
            report_date=report_date.isoformat(),
            anomalies=anomalies,
            optimization_suggestions=suggestions,
            bug_fix_proposals=bug_fix_proposals,
            stats=stats,
        )
        self.write_analysis(result)
        return result

    def write_analysis(self, result: AnalysisResult) -> Path:
        reports_dir = self.journal.reports_dir
        reports_dir.mkdir(parents=True, exist_ok=True)
        path = reports_dir / f"交易表现分析_{result.report_date}.md"
        lines = [
            f"# 交易表现分析 - {result.report_date}",
            "",
            "## 核心统计",
            "",
            f"- 交易次数：{result.stats.trades}",
            f"- 胜率：{result.stats.win_rate:.2f}%",
            f"- 盈亏比：{result.stats.profit_loss_ratio:.2f}",
            f"- 最大回撤：{result.stats.max_drawdown:.2f}%",
            f"- 累计收益：{result.stats.cumulative_pnl:.4f} USDT",
            f"- 手续费占比：{result.stats.fee_ratio:.2f}%",
            f"- 资金费率占比：{result.stats.funding_ratio:.2f}%",
            f"- 最大连续亏损次数：{result.stats.max_consecutive_losses}",
            "",
            "## 自动发现异常",
            "",
            *(f"- {item}" for item in result.anomalies),
            "",
            "## 自动优化建议",
            "",
            *(f"- {item}" for item in result.optimization_suggestions),
            "",
            "## BUG修复方案",
            "",
            *(f"- {item}" for item in result.bug_fix_proposals),
            "",
        ]
        path.write_text("\n".join(lines), encoding="utf-8")
        json_path = reports_dir / f"交易表现分析_{result.report_date}.json"
        json_path.write_text(
            json.dumps(asdict(result), ensure_ascii=False, indent=2, default=str),
            encoding="utf-8",
        )
        self.journal.event("performance_analysis_written", path=str(path), json_path=str(json_path))
        return path

    def _detect_anomalies(self, stats: TradingStats) -> list[str]:
        anomalies: list[str] = []
        if stats.trades == 0:
            anomalies.append("当日无成交，需确认策略是否持续空仓、信号是否过严或API是否异常。")
        if stats.max_drawdown >= self.max_drawdown_alert_pct:
            anomalies.append(f"最大回撤达到 {stats.max_drawdown:.2f}%，超过预警阈值。")
        if stats.max_consecutive_losses >= self.consecutive_loss_alert:
            anomalies.append(f"最大连续亏损 {stats.max_consecutive_losses} 次，存在趋势失效或震荡损耗。")
        if stats.fee_ratio >= self.fee_ratio_alert_pct:
            anomalies.append(f"手续费占比 {stats.fee_ratio:.2f}% 偏高，可能交易过频或仓位过大。")
        if stats.funding_ratio >= self.funding_ratio_alert_pct:
            anomalies.append(f"资金费率占比 {stats.funding_ratio:.2f}% 偏高，需检查持仓方向和隔夜成本。")
        events = self._read_recent_events()
        api_errors = [event for event in events if "api" in str(event.get("event", "")).lower() or "error" in event]
        if api_errors:
            anomalies.append(f"检测到 {len(api_errors)} 条API/异常事件，需复核连接稳定性和订单状态。")
        return anomalies or ["未发现重大异常。"]

    def _optimization_suggestions(self, stats: TradingStats, anomalies: list[str]) -> list[str]:
        suggestions: list[str] = []
        if stats.trades == 0:
            suggestions.append("降低信号最小K线数量或扩大监控周期，确认 BTC/ETH 实时K线数据连续。")
        if stats.win_rate and stats.win_rate < 35:
            suggestions.append("胜率偏低，建议增加趋势过滤：ADX、ATR扩张或高周期EMA方向确认。")
        if stats.profit_loss_ratio and stats.profit_loss_ratio < 1.5:
            suggestions.append("盈亏比偏低，建议拉大止盈距离或加入移动止损，减少过早止盈。")
        if stats.max_drawdown >= self.max_drawdown_alert_pct:
            suggestions.append("回撤偏高，建议降低单笔风险、延长冷却时间或限制连续亏损后的开仓。")
        if stats.fee_ratio >= self.fee_ratio_alert_pct:
            suggestions.append("手续费占比偏高，建议减少重复信号开仓，或在非突破初期降低交易频率。")
        if stats.funding_ratio >= self.funding_ratio_alert_pct:
            suggestions.append("资金费率成本偏高，建议在资金费率极端时暂停同方向持仓。")
        return suggestions or ["保持当前参数，继续观察至少一个完整波动周期。"]

    def _bug_fix_proposals(self, anomalies: list[str]) -> list[str]:
        proposals: list[str] = []
        joined = " ".join(anomalies)
        if "API" in joined or "异常" in joined:
            proposals.append("增加订单状态二次确认：下单后同时查询 order 与 fills，避免网络断开导致状态不一致。")
            proposals.append("为恢复失败增加本地锁文件，防止重启后重复下单。")
        if "无成交" in joined:
            proposals.append("增加信号快照日志，保存未触发原因：K线数量、EMA状态、突破状态和波动率过滤。")
        if "手续费" in joined:
            proposals.append("增加每日交易次数上限和同方向重复信号抑制。")
        return proposals or ["暂无必须修复的BUG，建议继续保留运行日志用于后续审计。"]

    def _read_recent_events(self) -> list[dict[str, object]]:
        if not self.journal.events_path.exists():
            return []
        events: list[dict[str, object]] = []
        for line in self.journal.events_path.read_text(encoding="utf-8").splitlines()[-500:]:
            try:
                events.append(json.loads(line))
            except json.JSONDecodeError:
                continue
        return events
