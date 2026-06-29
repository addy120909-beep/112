from __future__ import annotations

import json
import sqlite3
from contextlib import closing
from dataclasses import asdict
from datetime import UTC, datetime
from pathlib import Path
from typing import Any, Iterable

from trading_system.research.models import ResearchTrade


class ResearchDatabase:
    """SQLite storage for raw OKX history and normalized research trades."""

    def __init__(self, db_path: str | Path) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.init_schema()

    def init_schema(self) -> None:
        with closing(self.connect()) as connection:
            with connection:
                connection.execute(
                    """
                    CREATE TABLE IF NOT EXISTS raw_okx_records (
                        id INTEGER PRIMARY KEY AUTOINCREMENT,
                        source TEXT NOT NULL,
                        record_id TEXT NOT NULL,
                        inst_id TEXT NOT NULL DEFAULT '',
                        ts TEXT NOT NULL DEFAULT '',
                        payload_json TEXT NOT NULL,
                        collected_at TEXT NOT NULL,
                        UNIQUE(source, record_id, inst_id)
                    )
                    """
                )
                connection.execute(
                    """
                    CREATE TABLE IF NOT EXISTS research_trades (
                        trade_id TEXT PRIMARY KEY,
                        opened_at TEXT NOT NULL,
                        closed_at TEXT NOT NULL,
                        symbol TEXT NOT NULL,
                        direction TEXT NOT NULL,
                        leverage REAL NOT NULL DEFAULT 0,
                        margin REAL NOT NULL DEFAULT 0,
                        entry_price REAL NOT NULL DEFAULT 0,
                        exit_price REAL NOT NULL DEFAULT 0,
                        fees REAL NOT NULL DEFAULT 0,
                        funding_fee REAL NOT NULL DEFAULT 0,
                        holding_seconds REAL NOT NULL DEFAULT 0,
                        max_unrealized_profit REAL NOT NULL DEFAULT 0,
                        max_unrealized_loss REAL NOT NULL DEFAULT 0,
                        final_pnl REAL NOT NULL DEFAULT 0,
                        return_pct REAL NOT NULL DEFAULT 0,
                        is_profitable INTEGER NOT NULL DEFAULT 0,
                        close_reason TEXT NOT NULL DEFAULT '',
                        trade_source TEXT NOT NULL DEFAULT 'manual_or_unknown',
                        order_ids TEXT NOT NULL DEFAULT '',
                        raw_json TEXT NOT NULL DEFAULT '',
                        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                        updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                    )
                    """
                )
                connection.execute(
                    """
                    CREATE TABLE IF NOT EXISTS okx_collection_runs (
                        run_id TEXT PRIMARY KEY,
                        started_at TEXT NOT NULL,
                        finished_at TEXT NOT NULL DEFAULT '',
                        status TEXT NOT NULL,
                        records_collected INTEGER NOT NULL DEFAULT 0,
                        error TEXT NOT NULL DEFAULT ''
                    )
                    """
                )
                connection.execute(
                    """
                    CREATE TABLE IF NOT EXISTS strategy_suggestions (
                        suggestion_id TEXT PRIMARY KEY,
                        created_at TEXT NOT NULL,
                        title TEXT NOT NULL,
                        hypothesis TEXT NOT NULL,
                        proposed_change TEXT NOT NULL,
                        expected_effect TEXT NOT NULL DEFAULT '',
                        risk_note TEXT NOT NULL DEFAULT '',
                        status TEXT NOT NULL DEFAULT 'pending_approval',
                        approved_at TEXT NOT NULL DEFAULT '',
                        applied_at TEXT NOT NULL DEFAULT '',
                        raw_json TEXT NOT NULL DEFAULT ''
                    )
                    """
                )
                self._ensure_column(
                    connection,
                    "research_trades",
                    "trade_source",
                    "TEXT NOT NULL DEFAULT 'manual_or_unknown'",
                )
                connection.execute(
                    "CREATE INDEX IF NOT EXISTS idx_raw_source_ts ON raw_okx_records(source, ts)"
                )
                connection.execute(
                    "CREATE INDEX IF NOT EXISTS idx_raw_inst_ts ON raw_okx_records(inst_id, ts)"
                )
                connection.execute(
                    "CREATE INDEX IF NOT EXISTS idx_research_trades_symbol_time "
                    "ON research_trades(symbol, opened_at)"
                )
                connection.execute(
                    "CREATE INDEX IF NOT EXISTS idx_research_trades_source "
                    "ON research_trades(trade_source, opened_at)"
                )
                connection.execute(
                    "CREATE INDEX IF NOT EXISTS idx_research_trades_profit "
                    "ON research_trades(is_profitable, final_pnl)"
                )
                connection.execute(
                    "CREATE INDEX IF NOT EXISTS idx_strategy_suggestions_status "
                    "ON strategy_suggestions(status, created_at)"
                )

    def start_run(self) -> str:
        run_id = datetime.now(UTC).strftime("research-%Y%m%d-%H%M%S")
        with closing(self.connect()) as connection:
            with connection:
                connection.execute(
                    """
                    INSERT INTO okx_collection_runs (run_id, started_at, status)
                    VALUES (?, ?, ?)
                    """,
                    (run_id, self.now(), "running"),
                )
        return run_id

    def finish_run(self, run_id: str, status: str, records_collected: int, error: str = "") -> None:
        with closing(self.connect()) as connection:
            with connection:
                connection.execute(
                    """
                    UPDATE okx_collection_runs
                    SET finished_at = ?, status = ?, records_collected = ?, error = ?
                    WHERE run_id = ?
                    """,
                    (self.now(), status, records_collected, error, run_id),
                )

    def save_raw_records(self, source: str, records: Iterable[dict[str, Any]]) -> int:
        collected_at = self.now()
        rows = []
        for item in records:
            record_id = self.record_id(item)
            inst_id = str(item.get("instId") or item.get("instIdCode") or "")
            ts = str(item.get("ts") or item.get("uTime") or item.get("cTime") or "")
            rows.append((source, record_id, inst_id, ts, json.dumps(item, ensure_ascii=False), collected_at))
        if not rows:
            return 0
        with closing(self.connect()) as connection:
            with connection:
                before = connection.total_changes
                connection.executemany(
                    """
                    INSERT OR IGNORE INTO raw_okx_records
                    (source, record_id, inst_id, ts, payload_json, collected_at)
                    VALUES (?, ?, ?, ?, ?, ?)
                    """,
                    rows,
                )
                return connection.total_changes - before

    def raw_records(self, source: str | None = None) -> list[dict[str, Any]]:
        query = "SELECT source, payload_json FROM raw_okx_records"
        params: tuple[str, ...] = ()
        if source:
            query += " WHERE source = ?"
            params = (source,)
        query += " ORDER BY CAST(ts AS INTEGER), id"
        with closing(self.connect()) as connection:
            rows = connection.execute(query, params).fetchall()
        records = []
        for row in rows:
            payload = json.loads(str(row["payload_json"]))
            payload["_source"] = row["source"]
            records.append(payload)
        return records

    def save_research_trades(self, trades: Iterable[ResearchTrade]) -> int:
        rows = [asdict(trade) for trade in trades]
        if not rows:
            return 0
        columns = list(rows[0].keys())
        placeholders = ", ".join(["?"] * len(columns))
        assignments = ", ".join([f"{column} = excluded.{column}" for column in columns if column != "trade_id"])
        with closing(self.connect()) as connection:
            with connection:
                before = connection.total_changes
                for row in rows:
                    connection.execute(
                        f"""
                        INSERT INTO research_trades ({", ".join(columns)}, updated_at)
                        VALUES ({placeholders}, ?)
                        ON CONFLICT(trade_id) DO UPDATE SET {assignments}, updated_at = excluded.updated_at
                        """,
                        [row[column] for column in columns] + [self.now()],
                    )
                return connection.total_changes - before

    def research_trades(self) -> list[dict[str, Any]]:
        with closing(self.connect()) as connection:
            rows = connection.execute(
                "SELECT * FROM research_trades ORDER BY opened_at, trade_id"
            ).fetchall()
            return [dict(row) for row in rows]

    def save_strategy_suggestion(
        self,
        suggestion_id: str,
        title: str,
        hypothesis: str,
        proposed_change: str,
        expected_effect: str,
        risk_note: str,
        raw_json: str = "",
    ) -> None:
        with closing(self.connect()) as connection:
            with connection:
                connection.execute(
                    """
                    INSERT OR REPLACE INTO strategy_suggestions (
                        suggestion_id, created_at, title, hypothesis, proposed_change,
                        expected_effect, risk_note, status, raw_json
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, 'pending_approval', ?)
                    """,
                    (
                        suggestion_id,
                        self.now(),
                        title,
                        hypothesis,
                        proposed_change,
                        expected_effect,
                        risk_note,
                        raw_json,
                    ),
                )

    def _ensure_column(
        self,
        connection: sqlite3.Connection,
        table_name: str,
        column_name: str,
        column_definition: str,
    ) -> None:
        columns = {
            str(row["name"])
            for row in connection.execute(f"PRAGMA table_info({table_name})").fetchall()
        }
        if column_name not in columns:
            connection.execute(
                f"ALTER TABLE {table_name} ADD COLUMN {column_name} {column_definition}"
            )

    def connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.db_path)
        connection.row_factory = sqlite3.Row
        return connection

    def record_id(self, item: dict[str, Any]) -> str:
        for key in ("tradeId", "ordId", "billId", "posId", "fundingTime", "ts", "uTime", "cTime"):
            value = item.get(key)
            if value not in (None, ""):
                return str(value)
        return str(abs(hash(json.dumps(item, sort_keys=True, ensure_ascii=False))))

    def now(self) -> str:
        return datetime.now(UTC).isoformat(timespec="seconds")


class MarketSnapshotDatabase:
    """SQLite storage for per-trade market-state snapshots used by the AI researcher."""

    def __init__(self, db_path: str | Path) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.init_schema()

    def init_schema(self) -> None:
        with closing(self.connect()) as connection:
            with connection:
                connection.execute(
                    """
                    CREATE TABLE IF NOT EXISTS market_snapshots (
                        snapshot_id TEXT PRIMARY KEY,
                        trade_id TEXT NOT NULL,
                        snapshot_at TEXT NOT NULL,
                        symbol TEXT NOT NULL,
                        btc_price REAL NOT NULL DEFAULT 0,
                        eth_price REAL NOT NULL DEFAULT 0,
                        btc_dominance REAL NOT NULL DEFAULT 0,
                        volume REAL NOT NULL DEFAULT 0,
                        ema20 REAL NOT NULL DEFAULT 0,
                        ema60 REAL NOT NULL DEFAULT 0,
                        ema120 REAL NOT NULL DEFAULT 0,
                        rsi REAL NOT NULL DEFAULT 0,
                        macd REAL NOT NULL DEFAULT 0,
                        atr REAL NOT NULL DEFAULT 0,
                        funding_rate REAL NOT NULL DEFAULT 0,
                        open_interest REAL NOT NULL DEFAULT 0,
                        long_short_ratio REAL NOT NULL DEFAULT 0,
                        liquidation_value REAL NOT NULL DEFAULT 0,
                        volatility REAL NOT NULL DEFAULT 0,
                        session_name TEXT NOT NULL DEFAULT '',
                        weekday TEXT NOT NULL DEFAULT '',
                        us_market_open INTEGER NOT NULL DEFAULT 0,
                        asia_session INTEGER NOT NULL DEFAULT 0,
                        europe_session INTEGER NOT NULL DEFAULT 0,
                        macro_events_json TEXT NOT NULL DEFAULT '[]',
                        news_events_json TEXT NOT NULL DEFAULT '[]',
                        raw_json TEXT NOT NULL DEFAULT '',
                        created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                    )
                    """
                )
                connection.execute(
                    "CREATE INDEX IF NOT EXISTS idx_market_snapshots_trade ON market_snapshots(trade_id)"
                )

    def connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.db_path)
        connection.row_factory = sqlite3.Row
        return connection
