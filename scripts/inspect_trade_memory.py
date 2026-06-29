from __future__ import annotations

import sqlite3
from pathlib import Path


def main() -> None:
    db_path = Path("策略交易日志") / "trade_memory.db"
    with sqlite3.connect(db_path) as connection:
        trade_count = connection.execute("SELECT COUNT(*) FROM trades").fetchone()[0]
        open_count = connection.execute(
            "SELECT COUNT(*) FROM trades WHERE status = 'open'"
        ).fetchone()[0]
    print(f"db_exists={db_path.exists()}")
    print(f"trade_count={trade_count}")
    print(f"open_count={open_count}")


if __name__ == "__main__":
    main()
