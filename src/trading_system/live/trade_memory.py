from __future__ import annotations

import sqlite3
from contextlib import closing
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class TradeMemoryRecord:
    trade_id: str
    opened_at: str
    closed_at: str
    symbol: str
    direction: str
    leverage: float
    entry_price: float
    exit_price: float
    stop_loss_price: float
    take_profit_price: float
    signal_source: str
    ema: float
    ema20: float
    ema60: float
    rsi: float
    atr: float
    volume: float
    funding_rate: float
    oi_change: float
    holding_seconds: float
    max_unrealized_profit: float
    max_unrealized_loss: float
    final_pnl: float
    status: str
    raw_json: str = ""


class TradeMemory:
    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    def open_trade(
        self,
        trade_id: str,
        symbol: str,
        direction: str,
        leverage: float,
        entry_price: float,
        stop_loss_price: float,
        take_profit_price: float,
        signal_source: str,
        ema: float,
        ema20: float,
        ema60: float,
        rsi: float,
        atr: float,
        volume: float,
        funding_rate: float,
        oi_change: float,
        raw_json: str = "",
    ) -> None:
        opened_at = datetime.now().isoformat(timespec="seconds")
        record = TradeMemoryRecord(
            trade_id=trade_id,
            opened_at=opened_at,
            closed_at="",
            symbol=symbol,
            direction=direction,
            leverage=leverage,
            entry_price=entry_price,
            exit_price=0.0,
            stop_loss_price=stop_loss_price,
            take_profit_price=take_profit_price,
            signal_source=signal_source,
            ema=ema,
            ema20=ema20,
            ema60=ema60,
            rsi=rsi,
            atr=atr,
            volume=volume,
            funding_rate=funding_rate,
            oi_change=oi_change,
            holding_seconds=0.0,
            max_unrealized_profit=0.0,
            max_unrealized_loss=0.0,
            final_pnl=0.0,
            status="open",
            raw_json=raw_json,
        )
        with closing(self._connect()) as connection:
            with connection:
                self._insert_or_replace(connection, record)

    def update_unrealized(self, trade_id: str, current_unrealized_pnl: float) -> None:
        with closing(self._connect()) as connection:
            row = connection.execute(
                "SELECT max_unrealized_profit, max_unrealized_loss FROM trades WHERE trade_id = ?",
                (trade_id,),
            ).fetchone()
            if row is None:
                return
            max_profit = max(float(row["max_unrealized_profit"] or 0.0), current_unrealized_pnl)
            max_loss = min(float(row["max_unrealized_loss"] or 0.0), current_unrealized_pnl)
            with connection:
                connection.execute(
                    """
                    UPDATE trades
                    SET max_unrealized_profit = ?, max_unrealized_loss = ?, updated_at = ?
                    WHERE trade_id = ?
                    """,
                    (max_profit, max_loss, datetime.now().isoformat(timespec="seconds"), trade_id),
                )

    def update_open_metrics(self, trade_id: str, current_unrealized_pnl: float, holding_seconds: float) -> None:
        with closing(self._connect()) as connection:
            row = connection.execute(
                "SELECT max_unrealized_profit, max_unrealized_loss FROM trades WHERE trade_id = ? AND status = 'open'",
                (trade_id,),
            ).fetchone()
            if row is None:
                return
            max_profit = max(float(row["max_unrealized_profit"] or 0.0), current_unrealized_pnl)
            max_loss = min(float(row["max_unrealized_loss"] or 0.0), current_unrealized_pnl)
            with connection:
                connection.execute(
                    """
                    UPDATE trades
                    SET holding_seconds = ?, max_unrealized_profit = ?,
                        max_unrealized_loss = ?, final_pnl = ?, updated_at = ?
                    WHERE trade_id = ? AND status = 'open'
                    """,
                    (
                        max(0.0, holding_seconds),
                        max_profit,
                        max_loss,
                        current_unrealized_pnl,
                        datetime.now().isoformat(timespec="seconds"),
                        trade_id,
                    ),
                )

    def close_trade(self, trade_id: str, exit_price: float, final_pnl: float) -> None:
        closed_at = datetime.now().isoformat(timespec="seconds")
        with closing(self._connect()) as connection:
            row = connection.execute(
                "SELECT opened_at FROM trades WHERE trade_id = ?",
                (trade_id,),
            ).fetchone()
            if row is None:
                return
            holding_seconds = self._holding_seconds(str(row["opened_at"]), closed_at)
            with connection:
                connection.execute(
                    """
                    UPDATE trades
                    SET closed_at = ?, exit_price = ?, holding_seconds = ?, final_pnl = ?,
                        status = 'closed', updated_at = ?
                    WHERE trade_id = ?
                    """,
                    (
                        closed_at,
                        exit_price,
                        holding_seconds,
                        final_pnl,
                        closed_at,
                        trade_id,
                    ),
                )

    def list_trades(self) -> list[dict[str, Any]]:
        with closing(self._connect()) as connection:
            rows = connection.execute("SELECT * FROM trades ORDER BY opened_at").fetchall()
            return [dict(row) for row in rows]

    def _init_schema(self) -> None:
        with closing(self._connect()) as connection:
            with connection:
                connection.execute(
                    """
                    CREATE TABLE IF NOT EXISTS trades (
                    trade_id TEXT PRIMARY KEY,
                    opened_at TEXT NOT NULL,
                    closed_at TEXT NOT NULL DEFAULT '',
                    symbol TEXT NOT NULL,
                    direction TEXT NOT NULL,
                    leverage REAL NOT NULL DEFAULT 0,
                    entry_price REAL NOT NULL DEFAULT 0,
                    exit_price REAL NOT NULL DEFAULT 0,
                    stop_loss_price REAL NOT NULL DEFAULT 0,
                    take_profit_price REAL NOT NULL DEFAULT 0,
                    signal_source TEXT NOT NULL DEFAULT '',
                    ema REAL NOT NULL DEFAULT 0,
                    ema20 REAL NOT NULL DEFAULT 0,
                    ema60 REAL NOT NULL DEFAULT 0,
                    rsi REAL NOT NULL DEFAULT 0,
                    atr REAL NOT NULL DEFAULT 0,
                    volume REAL NOT NULL DEFAULT 0,
                    funding_rate REAL NOT NULL DEFAULT 0,
                    oi_change REAL NOT NULL DEFAULT 0,
                    holding_seconds REAL NOT NULL DEFAULT 0,
                    max_unrealized_profit REAL NOT NULL DEFAULT 0,
                    max_unrealized_loss REAL NOT NULL DEFAULT 0,
                    final_pnl REAL NOT NULL DEFAULT 0,
                    status TEXT NOT NULL DEFAULT 'open',
                    raw_json TEXT NOT NULL DEFAULT '',
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                    )
                    """
                )
                connection.execute(
                    "CREATE INDEX IF NOT EXISTS idx_trades_symbol_time ON trades(symbol, opened_at)"
                )
                connection.execute(
                    "CREATE INDEX IF NOT EXISTS idx_trades_status ON trades(status)"
                )

    def _insert_or_replace(self, connection: sqlite3.Connection, record: TradeMemoryRecord) -> None:
        payload = asdict(record)
        columns = list(payload.keys())
        placeholders = ", ".join(["?"] * len(columns))
        connection.execute(
            f"""
            INSERT OR REPLACE INTO trades ({", ".join(columns)}, updated_at)
            VALUES ({placeholders}, ?)
            """,
            [payload[column] for column in columns] + [datetime.now().isoformat(timespec="seconds")],
        )

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.db_path)
        connection.row_factory = sqlite3.Row
        return connection

    def _holding_seconds(self, opened_at: str, closed_at: str) -> float:
        try:
            opened = datetime.fromisoformat(opened_at)
            closed = datetime.fromisoformat(closed_at)
            return max(0.0, (closed - opened).total_seconds())
        except ValueError:
            return 0.0
