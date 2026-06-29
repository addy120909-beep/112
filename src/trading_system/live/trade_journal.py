from __future__ import annotations

import csv
import json
from dataclasses import asdict, dataclass, field
from datetime import date, datetime
from pathlib import Path
from typing import Any


@dataclass
class TradeRecord:
    trade_id: str
    inst_id: str
    side: str
    entry_time: str
    entry_price: float
    size: float
    leverage: float
    exit_time: str = ""
    exit_price: float = 0.0
    reason: str = ""
    gross_pnl: float = 0.0
    fees: float = 0.0
    funding: float = 0.0
    net_pnl: float = 0.0


@dataclass
class TradingStats:
    trades: int = 0
    wins: int = 0
    losses: int = 0
    win_rate: float = 0.0
    profit_loss_ratio: float = 0.0
    max_drawdown: float = 0.0
    cumulative_return: float = 0.0
    cumulative_pnl: float = 0.0
    fee_ratio: float = 0.0
    funding_ratio: float = 0.0
    consecutive_losses: int = 0
    max_consecutive_losses: int = 0


class TradeJournal:
    def __init__(self, root: Path) -> None:
        self.root = root
        self.root.mkdir(parents=True, exist_ok=True)
        self.events_path = self.root / "events.jsonl"
        self.signals_path = self.root / "signals.csv"
        self.orders_path = self.root / "orders.csv"
        self.fills_path = self.root / "fills.csv"
        self.trades_path = self.root / "trades.csv"
        self.reports_dir = self.root / "reports"
        self.reports_dir.mkdir(parents=True, exist_ok=True)
        self.open_trades: dict[str, TradeRecord] = {}
        self.closed_trades: list[TradeRecord] = []
        self.equity_points: list[tuple[str, float]] = []
        self.initial_equity: float | None = None
        self._ensure_csv_files()

    def event(self, event: str, **payload: Any) -> None:
        record = {"ts": datetime.now().isoformat(timespec="seconds"), "event": event, **payload}
        with self.events_path.open("a", encoding="utf-8") as file:
            file.write(json.dumps(record, ensure_ascii=False, default=str) + "\n")

    def signal(self, **payload: Any) -> None:
        self._append_csv(self.signals_path, payload)
        self.event("signal", **payload)

    def order(self, **payload: Any) -> None:
        self._append_csv(self.orders_path, payload)
        self.event("order", **payload)

    def fill(self, **payload: Any) -> None:
        self._append_csv(self.fills_path, payload)
        self.event("fill", **payload)

    def equity(self, total_equity: float) -> None:
        if total_equity <= 0:
            return
        if self.initial_equity is None:
            self.initial_equity = total_equity
        self.equity_points.append((datetime.now().isoformat(timespec="seconds"), total_equity))

    def open_trade(
        self,
        trade_id: str,
        inst_id: str,
        side: str,
        entry_price: float,
        size: float,
        leverage: float,
    ) -> None:
        self.open_trades[inst_id] = TradeRecord(
            trade_id=trade_id,
            inst_id=inst_id,
            side=side,
            entry_time=datetime.now().isoformat(timespec="seconds"),
            entry_price=entry_price,
            size=size,
            leverage=leverage,
        )

    def close_trade(
        self,
        inst_id: str,
        exit_price: float,
        reason: str,
        fees: float = 0.0,
        funding: float = 0.0,
    ) -> TradeRecord | None:
        trade = self.open_trades.pop(inst_id, None)
        if trade is None:
            return None
        direction = 1 if trade.side == "buy" else -1
        trade.exit_time = datetime.now().isoformat(timespec="seconds")
        trade.exit_price = exit_price
        trade.reason = reason
        trade.gross_pnl = direction * (exit_price - trade.entry_price) * trade.size
        trade.fees = fees
        trade.funding = funding
        trade.net_pnl = trade.gross_pnl + funding - fees
        self.closed_trades.append(trade)
        self._append_csv(self.trades_path, asdict(trade))
        self.event("trade_closed", **asdict(trade))
        return trade

    def stats(self, trades: list[TradeRecord] | None = None) -> TradingStats:
        selected = trades if trades is not None else self.closed_trades
        wins = [trade for trade in selected if trade.net_pnl > 0]
        losses = [trade for trade in selected if trade.net_pnl < 0]
        gross_profit = sum(trade.net_pnl for trade in wins)
        gross_loss = abs(sum(trade.net_pnl for trade in losses))
        total_fees = sum(abs(trade.fees) for trade in selected)
        total_funding = sum(abs(trade.funding) for trade in selected)
        cumulative_pnl = sum(trade.net_pnl for trade in selected)
        denominator = abs(cumulative_pnl) if cumulative_pnl else 1.0

        consecutive = 0
        max_consecutive = 0
        for trade in selected:
            if trade.net_pnl < 0:
                consecutive += 1
                max_consecutive = max(max_consecutive, consecutive)
            else:
                consecutive = 0

        return TradingStats(
            trades=len(selected),
            wins=len(wins),
            losses=len(losses),
            win_rate=(len(wins) / len(selected) * 100) if selected else 0.0,
            profit_loss_ratio=(gross_profit / gross_loss) if gross_loss else gross_profit,
            max_drawdown=self.max_drawdown(),
            cumulative_return=self.cumulative_return(),
            cumulative_pnl=cumulative_pnl,
            fee_ratio=total_fees / denominator * 100,
            funding_ratio=total_funding / denominator * 100,
            consecutive_losses=consecutive,
            max_consecutive_losses=max_consecutive,
        )

    def max_drawdown(self) -> float:
        peak = 0.0
        max_dd = 0.0
        for _ts, equity in self.equity_points:
            peak = max(peak, equity)
            if peak > 0:
                max_dd = max(max_dd, (peak - equity) / peak * 100)
        return max_dd

    def cumulative_return(self) -> float:
        if not self.equity_points or self.initial_equity in (None, 0):
            return 0.0
        return (self.equity_points[-1][1] - self.initial_equity) / self.initial_equity * 100

    def write_report(self, report_type: str, report_date: date | None = None) -> Path:
        report_date = report_date or datetime.now().date()
        stats = self.stats()
        path = self.reports_dir / f"{report_type}_{report_date.isoformat()}.md"
        lines = [
            f"# {report_type} 报告 - {report_date.isoformat()}",
            "",
            f"- 交易次数：{stats.trades}",
            f"- 胜率：{stats.win_rate:.2f}%",
            f"- 盈亏比：{stats.profit_loss_ratio:.2f}",
            f"- 最大回撤：{stats.max_drawdown:.2f}%",
            f"- 累计收益：{stats.cumulative_pnl:.4f} USDT",
            f"- 累计收益率：{stats.cumulative_return:.2f}%",
            f"- 手续费占比：{stats.fee_ratio:.2f}%",
            f"- 资金费率占比：{stats.funding_ratio:.2f}%",
            f"- 当前连续亏损次数：{stats.consecutive_losses}",
            f"- 最大连续亏损次数：{stats.max_consecutive_losses}",
            "",
            "## 最近平仓",
            "",
        ]
        for trade in self.closed_trades[-20:]:
            lines.append(
                f"- {trade.exit_time} {trade.inst_id} {trade.reason} "
                f"净盈亏 {trade.net_pnl:.4f} USDT"
            )
        path.write_text("\n".join(lines) + "\n", encoding="utf-8")
        self.event("report_written", report_type=report_type, path=str(path), stats=asdict(stats))
        return path

    def _ensure_csv_files(self) -> None:
        self._ensure_csv(
            self.signals_path,
            ["ts", "inst_id", "symbol", "side", "price", "reason"],
        )
        self._ensure_csv(
            self.orders_path,
            ["ts", "event", "inst_id", "side", "size", "price", "status", "order_id", "client_order_id", "reason"],
        )
        self._ensure_csv(
            self.fills_path,
            ["ts", "inst_id", "ord_id", "side", "fill_px", "fill_sz", "fee", "fee_ccy"],
        )
        self._ensure_csv(
            self.trades_path,
            list(TradeRecord.__dataclass_fields__.keys()),
        )

    def _ensure_csv(self, path: Path, headers: list[str]) -> None:
        if path.exists():
            return
        with path.open("w", encoding="utf-8", newline="") as file:
            csv.DictWriter(file, fieldnames=headers).writeheader()

    def _append_csv(self, path: Path, payload: dict[str, Any]) -> None:
        with path.open("r", encoding="utf-8", newline="") as file:
            headers = next(csv.reader(file))
        row = {header: payload.get(header, "") for header in headers}
        with path.open("a", encoding="utf-8", newline="") as file:
            csv.DictWriter(file, fieldnames=headers).writerow(row)
