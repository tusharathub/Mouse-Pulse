"""SQLite connection management and transaction helpers."""

from __future__ import annotations

import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path


class DatabaseManager:
    """Manages local SQLite connections configured for WAL crash safety."""

    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path

    def connect(self) -> sqlite3.Connection:
        """Open a SQLite connection with recommended pragmas enabled."""
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        conn = sqlite3.connect(
            str(self.db_path),
            timeout=10.0,
            isolation_level=None,
            check_same_thread=False,
        )
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode = WAL;")
        conn.execute("PRAGMA synchronous = NORMAL;")
        conn.execute("PRAGMA foreign_keys = ON;")
        conn.execute("PRAGMA busy_timeout = 5000;")
        return conn

    @contextmanager
    def connection(self) -> Iterator[sqlite3.Connection]:
        """Yield a SQLite connection and guarantee it is closed on exit."""
        conn = self.connect()
        try:
            yield conn
        finally:
            conn.close()

    @contextmanager
    def transaction(self, conn: sqlite3.Connection | None = None) -> Iterator[sqlite3.Connection]:
        """Run a block inside an explicit ``BEGIN IMMEDIATE`` SQLite transaction."""
        owns_conn = conn is None
        active_conn = conn if conn is not None else self.connect()
        try:
            active_conn.execute("BEGIN IMMEDIATE;")
            yield active_conn
            active_conn.execute("COMMIT;")
        except Exception:
            if active_conn.in_transaction:
                active_conn.execute("ROLLBACK;")
            raise
        finally:
            if owns_conn:
                active_conn.close()

    def check_health(self) -> tuple[bool, str]:
        """Verify database connectivity and quick integrity check."""
        try:
            with self.connection() as conn:
                row = conn.execute("PRAGMA quick_check(1);").fetchone()
                status = row[0] if row else "unknown"
                return status == "ok", f"SQLite WAL ({status})"
        except sqlite3.Error as exc:
            return False, f"SQLite error: {exc}"
