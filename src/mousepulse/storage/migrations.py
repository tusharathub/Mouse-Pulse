"""Versioned SQLite schema migrations for MousePulse."""

from __future__ import annotations

import logging
import sqlite3
from dataclasses import dataclass
from datetime import datetime, timezone

from mousepulse.storage.database import DatabaseManager

logger = logging.getLogger("mousepulse.storage.migrations")


@dataclass(frozen=True)
class Migration:
    """Single numbered database migration."""

    version: int
    name: str
    sql: str


MIGRATIONS: tuple[Migration, ...] = (
    Migration(
        version=1,
        name="initial_schema",
        sql="""
        CREATE TABLE IF NOT EXISTS daily_stats (
            date TEXT PRIMARY KEY,
            total_distance_px REAL NOT NULL DEFAULT 0.0,
            total_left_clicks INTEGER NOT NULL DEFAULT 0,
            total_right_clicks INTEGER NOT NULL DEFAULT 0,
            total_middle_clicks INTEGER NOT NULL DEFAULT 0,
            total_scroll_events INTEGER NOT NULL DEFAULT 0,
            total_scroll_delta INTEGER NOT NULL DEFAULT 0,
            active_time_seconds REAL NOT NULL DEFAULT 0.0,
            idle_time_seconds REAL NOT NULL DEFAULT 0.0,
            movement_event_count INTEGER NOT NULL DEFAULT 0
        );

        CREATE TABLE IF NOT EXISTS hourly_stats (
            date TEXT NOT NULL,
            hour INTEGER NOT NULL CHECK(hour BETWEEN 0 AND 23),
            distance_px REAL NOT NULL DEFAULT 0.0,
            click_count INTEGER NOT NULL DEFAULT 0,
            scroll_events INTEGER NOT NULL DEFAULT 0,
            active_time_seconds REAL NOT NULL DEFAULT 0.0,
            idle_time_seconds REAL NOT NULL DEFAULT 0.0,
            PRIMARY KEY (date, hour)
        );

        CREATE TABLE IF NOT EXISTS application_usage (
            date TEXT NOT NULL,
            application_name TEXT NOT NULL,
            process_identifier INTEGER NOT NULL DEFAULT 0,
            executable_name TEXT NOT NULL DEFAULT '',
            foreground_duration_seconds REAL NOT NULL DEFAULT 0.0,
            active_mouse_duration_seconds REAL NOT NULL DEFAULT 0.0,
            distance_px REAL NOT NULL DEFAULT 0.0,
            click_count INTEGER NOT NULL DEFAULT 0,
            PRIMARY KEY (date, application_name, process_identifier)
        );

        CREATE TABLE IF NOT EXISTS monitor_configurations (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            monitor_identifier TEXT NOT NULL,
            resolution_width INTEGER NOT NULL,
            resolution_height INTEGER NOT NULL,
            monitor_position_x INTEGER NOT NULL,
            monitor_position_y INTEGER NOT NULL,
            primary_monitor INTEGER NOT NULL CHECK(primary_monitor IN (0, 1)),
            scale_percent INTEGER,
            detected_at TEXT NOT NULL
        );

        CREATE INDEX IF NOT EXISTS idx_hourly_stats_date
            ON hourly_stats (date);

        CREATE INDEX IF NOT EXISTS idx_application_usage_date
            ON application_usage (date);

        CREATE INDEX IF NOT EXISTS idx_monitor_configurations_detected_at
            ON monitor_configurations (detected_at);
        """,
    ),
)


def _ensure_migrations_table(conn: sqlite3.Connection) -> None:
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS schema_migrations (
            version INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            applied_at TEXT NOT NULL
        );
        """
    )


def get_applied_versions(conn: sqlite3.Connection) -> set[int]:
    """Return the set of already applied migration versions."""
    _ensure_migrations_table(conn)
    rows = conn.execute("SELECT version FROM schema_migrations;").fetchall()
    return {int(row["version"]) for row in rows}


def apply_migrations(db_manager: DatabaseManager) -> list[int]:
    """Apply all pending migrations inside transactions and return newly applied versions."""
    applied_now: list[int] = []
    conn = db_manager.connect()
    try:
        applied = get_applied_versions(conn)
        for migration in sorted(MIGRATIONS, key=lambda m: m.version):
            if migration.version in applied:
                continue
            logger.info("Applying migration v%d: %s", migration.version, migration.name)
            with db_manager.transaction(conn):
                for statement in migration.sql.split(";"):
                    stmt = statement.strip()
                    if stmt:
                        conn.execute(stmt)
                conn.execute(
                    """
                    INSERT INTO schema_migrations (version, name, applied_at)
                    VALUES (?, ?, ?);
                    """,
                    (
                        migration.version,
                        migration.name,
                        datetime.now(timezone.utc).isoformat(),
                    ),
                )
            applied_now.append(migration.version)
        return applied_now
    finally:
        conn.close()
