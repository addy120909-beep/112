from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from typing import Any, Callable

from trading_system.execution.okx_client import OKXClient, OKXClientConfig, load_dotenv
from trading_system.research.database import ResearchDatabase
from trading_system.research.models import ResearchTrade


@dataclass(frozen=True)
class CollectionSummary:
    run_id: str
    records_collected: int
    research_trades_written: int
    status: str
    error: str = ""
    warnings: tuple[str, ...] = ()


class OKXHistoryCollector:
    """Read-only OKX history collector for the AI research database."""

    def __init__(
        self,
        database: ResearchDatabase,
        client: OKXClient | None = None,
        symbols: list[str] | None = None,
    ) -> None:
        self.database = database
        self.client = client or OKXClient(config=OKXClientConfig.from_env())
        self.symbols = symbols or ["BTC-USDT-SWAP", "ETH-USDT-SWAP"]
        self.warnings: list[str] = []

    @classmethod
    def from_env(
        cls,
        db_path: str | Path,
        symbols: list[str] | None = None,
        env_path: str | Path | None = None,
    ) -> "OKXHistoryCollector":
        if env_path:
            load_dotenv(Path(env_path))
        return cls(database=ResearchDatabase(db_path), symbols=symbols)

    def collect_all(self, max_pages: int = 20, include_archive: bool = True) -> CollectionSummary:
        run_id = self.database.start_run()
        records_collected = 0
        research_trades_written = 0
        self.warnings = []
        try:
            records_collected += self.collect_private_history(max_pages=max_pages, include_archive=include_archive)
            records_collected += self.collect_public_history(max_pages=max_pages)
            trades = self.assemble_research_trades()
            research_trades_written = self.database.save_research_trades(trades)
            status = "partial" if self.warnings else "ok"
            self.database.finish_run(run_id, status, records_collected, "\n".join(self.warnings))
            return CollectionSummary(
                run_id=run_id,
                records_collected=records_collected,
                research_trades_written=research_trades_written,
                status=status,
                warnings=tuple(self.warnings),
            )
        except Exception as exc:
            self.database.finish_run(run_id, "error", records_collected, str(exc))
            return CollectionSummary(
                run_id=run_id,
                records_collected=records_collected,
                research_trades_written=research_trades_written,
                status="error",
                error=str(exc),
                warnings=tuple(self.warnings),
            )

    def collect_private_history(self, max_pages: int = 20, include_archive: bool = True) -> int:
        total = 0
        for symbol in self.symbols:
            total += self._collect_paginated(
                "fills_history",
                lambda cursor, inst_id=symbol: self.client.get_fills_history(inst_id=inst_id, after=cursor),
                max_pages=max_pages,
            )
            total += self._collect_paginated(
                "orders_history",
                lambda cursor, inst_id=symbol: self.client.get_orders_history(inst_id=inst_id, after=cursor),
                max_pages=max_pages,
            )
            total += self._collect_paginated(
                "positions_history",
                lambda cursor, inst_id=symbol: self.client.get_positions_history(inst_id=inst_id, after=cursor),
                max_pages=max_pages,
            )
            if include_archive:
                total += self._collect_paginated(
                    "orders_history_archive",
                    lambda cursor, inst_id=symbol: self.client.get_orders_history_archive(
                        inst_id=inst_id,
                        after=cursor,
                    ),
                    max_pages=max_pages,
                )
        total += self._collect_paginated(
            "account_bills",
            lambda cursor: self.client.get_account_bills(after=cursor),
            max_pages=max_pages,
        )
        if include_archive:
            total += self._collect_paginated(
                "account_bills_archive",
                lambda cursor: self.client.get_account_bills_archive(after=cursor),
                max_pages=max_pages,
            )
        return total

    def collect_public_history(self, max_pages: int = 20) -> int:
        total = 0
        for symbol in self.symbols:
            total += self._collect_paginated(
                "funding_rate_history",
                lambda cursor, inst_id=symbol: self.client.get_funding_rate_history(inst_id=inst_id, after=cursor),
                max_pages=max_pages,
            )
        return total

    def assemble_research_trades(self) -> list[ResearchTrade]:
        fills = self.database.raw_records("fills_history")
        bills = self.database.raw_records("account_bills") + self.database.raw_records("account_bills_archive")
        positions = self.database.raw_records("positions_history")
        leverage_by_symbol = self._latest_leverage_by_symbol(positions)
        assembler = _TradeAssembler(bills=bills, leverage_by_symbol=leverage_by_symbol)
        return assembler.assemble(fills)

    def _collect_paginated(
        self,
        source: str,
        fetch_page: Callable[[str | None], dict[str, Any]],
        max_pages: int,
    ) -> int:
        cursor: str | None = None
        seen_cursors: set[str] = set()
        total = 0
        for _ in range(max_pages):
            try:
                response = fetch_page(cursor)
            except Exception as exc:
                self.warnings.append(f"{source} cursor={cursor or ''}: {exc}")
                break
            data = response.get("data") or []
            if not data:
                break
            total += self.database.save_raw_records(source, data)
            next_cursor = self._next_cursor(data)
            if not next_cursor or next_cursor in seen_cursors:
                break
            seen_cursors.add(next_cursor)
            cursor = next_cursor
        return total

    def _next_cursor(self, data: list[dict[str, Any]]) -> str:
        last = data[-1]
        for key in ("tradeId", "ordId", "billId", "posId", "fundingTime", "ts", "uTime", "cTime"):
            value = last.get(key)
            if value not in (None, ""):
                return str(value)
        return ""

    def _latest_leverage_by_symbol(self, positions: list[dict[str, Any]]) -> dict[str, float]:
        result: dict[str, float] = {}
        for item in sorted(positions, key=lambda row: str(row.get("uTime") or row.get("cTime") or row.get("ts") or "")):
            inst_id = str(item.get("instId") or "")
            leverage = _to_float(item.get("lever"))
            if inst_id and leverage:
                result[inst_id] = leverage
        return result


class _TradeAssembler:
    def __init__(self, bills: list[dict[str, Any]], leverage_by_symbol: dict[str, float]) -> None:
        self.bills = bills
        self.leverage_by_symbol = leverage_by_symbol

    def assemble(self, fills: list[dict[str, Any]]) -> list[ResearchTrade]:
        states: dict[tuple[str, str], _PositionState] = {}
        trades: list[ResearchTrade] = []
        for fill in sorted(fills, key=lambda item: int(_to_float(item.get("ts")))):
            inst_id = str(fill.get("instId") or "")
            if inst_id not in {"BTC-USDT-SWAP", "ETH-USDT-SWAP"}:
                continue
            pos_side = str(fill.get("posSide") or "net")
            key = (inst_id, pos_side)
            state = states.setdefault(
                key,
                _PositionState(symbol=inst_id, leverage=self.leverage_by_symbol.get(inst_id, 0.0)),
            )
            trades.extend(state.apply_fill(fill, self._funding_between))
        return trades

    def _funding_between(self, symbol: str, start_ms: int, end_ms: int) -> float:
        total = 0.0
        for bill in self.bills:
            if str(bill.get("instId") or "") != symbol:
                continue
            ts = int(_to_float(bill.get("ts") or bill.get("uTime") or bill.get("cTime")))
            if not start_ms <= ts <= end_ms:
                continue
            type_text = f"{bill.get('type', '')} {bill.get('subType', '')} {bill.get('billType', '')}".lower()
            if "funding" in type_text or str(bill.get("type")) == "8":
                total += _to_float(bill.get("balChg") or bill.get("pnl") or bill.get("fee"))
        return total


@dataclass
class _PositionState:
    symbol: str
    leverage: float
    quantity: float = 0.0
    entry_price: float = 0.0
    opened_ms: int = 0
    fees: float = 0.0
    realized_pnl: float = 0.0
    order_ids: list[str] | None = None
    raw_fills: list[dict[str, Any]] | None = None

    def apply_fill(
        self,
        fill: dict[str, Any],
        funding_between: Callable[[str, int, int], float],
    ) -> list[ResearchTrade]:
        self.order_ids = self.order_ids or []
        self.raw_fills = self.raw_fills or []
        ts = int(_to_float(fill.get("ts")))
        price = _to_float(fill.get("fillPx") or fill.get("px"))
        size = abs(_to_float(fill.get("fillSz") or fill.get("sz")))
        if not ts or not price or not size:
            return []
        signed_qty = size if str(fill.get("side", "")).lower() == "buy" else -size
        fee = _to_float(fill.get("fee"))
        fill_pnl = _to_float(fill.get("fillPnl") or fill.get("pnl"))
        if fill.get("ordId"):
            self.order_ids.append(str(fill.get("ordId")))
        self.raw_fills.append(fill)

        if self.quantity == 0:
            self._open(ts, signed_qty, price, fee)
            return []

        if self.quantity * signed_qty > 0:
            self._increase(signed_qty, price, fee)
            return []

        closed_qty = min(abs(self.quantity), abs(signed_qty))
        self.fees += abs(fee)
        if fill_pnl:
            self.realized_pnl += fill_pnl
        else:
            self.realized_pnl += (price - self.entry_price) * closed_qty * (1 if self.quantity > 0 else -1)
        self.quantity += signed_qty
        if abs(self.quantity) > 1e-12:
            return []

        funding_fee = funding_between(self.symbol, self.opened_ms, ts)
        trade = self._close(ts, price, funding_fee, "position_flat")
        self._reset()
        return [trade]

    def _open(self, ts: int, signed_qty: float, price: float, fee: float) -> None:
        self.opened_ms = ts
        self.quantity = signed_qty
        self.entry_price = price
        self.fees = abs(fee)
        self.realized_pnl = 0.0

    def _increase(self, signed_qty: float, price: float, fee: float) -> None:
        total_abs = abs(self.quantity) + abs(signed_qty)
        if total_abs:
            self.entry_price = (self.entry_price * abs(self.quantity) + price * abs(signed_qty)) / total_abs
        self.quantity += signed_qty
        self.fees += abs(fee)

    def _close(self, closed_ms: int, exit_price: float, funding_fee: float, close_reason: str) -> ResearchTrade:
        opened_at = _iso_from_ms(self.opened_ms)
        closed_at = _iso_from_ms(closed_ms)
        gross_pnl = self.realized_pnl
        final_pnl = gross_pnl + funding_fee - self.fees
        notional = abs(self.entry_price * sum(abs(_to_float(item.get("fillSz") or item.get("sz"))) for item in self.raw_fills or []))
        margin = notional / self.leverage if self.leverage else 0.0
        return_pct = final_pnl / margin * 100 if margin else 0.0
        direction = "long" if (self.raw_fills or [{}])[0].get("side") == "buy" else "short"
        trade_id = f"{self.symbol}-{self.opened_ms}-{closed_ms}"
        return ResearchTrade(
            trade_id=trade_id,
            opened_at=opened_at,
            closed_at=closed_at,
            symbol=self.symbol,
            direction=direction,
            leverage=self.leverage,
            margin=margin,
            entry_price=self.entry_price,
            exit_price=exit_price,
            fees=self.fees,
            funding_fee=funding_fee,
            holding_seconds=max(0.0, (closed_ms - self.opened_ms) / 1000),
            max_unrealized_profit=0.0,
            max_unrealized_loss=0.0,
            final_pnl=final_pnl,
            return_pct=return_pct,
            is_profitable=1 if final_pnl > 0 else 0,
            close_reason=close_reason,
            trade_source=self._trade_source(),
            order_ids=",".join(sorted(set(self.order_ids or []))),
            raw_json=json.dumps(self.raw_fills or [], ensure_ascii=False),
        )

    def _reset(self) -> None:
        self.quantity = 0.0
        self.entry_price = 0.0
        self.opened_ms = 0
        self.fees = 0.0
        self.realized_pnl = 0.0
        self.order_ids = []
        self.raw_fills = []

    def _trade_source(self) -> str:
        client_ids = [str(item.get("clOrdId") or "").lower() for item in self.raw_fills or []]
        if any(
            client_id.startswith(
                ("opbtcusdt", "opethusdt", "clbtcusdt", "clethusdt", "adbtcusdt", "adethusdt")
            )
            for client_id in client_ids
        ):
            return "strategy"
        if any(client_id.startswith(("codex", "dash")) for client_id in client_ids):
            return "execution_test"
        if any(client_id.startswith(("op", "cl")) for client_id in client_ids):
            return "execution_test"
        return "manual_or_unknown"


def _iso_from_ms(timestamp_ms: int) -> str:
    return datetime.fromtimestamp(timestamp_ms / 1000).isoformat(timespec="seconds")


def _to_float(value: Any) -> float:
    try:
        if value in (None, ""):
            return 0.0
        return float(value)
    except (TypeError, ValueError):
        return 0.0
