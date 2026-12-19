"""Local SQLite repository for reading and batch-writing MousePulse metrics."""

from __future__ import annotations

import csv
import logging
import sqlite3
import threading
from datetime import date, timedelta
from pathlib import Path

from mousepulse.core.models import (
    AppUsageStats,
    DailyStats,
    HourlyStats,
    MetricsDelta,
    MonitorInfo,
)
from mousepulse.storage.database import DatabaseManager
from mousepulse.storage.migrations import apply_migrations

logger = logging.getLogger("mousepulse.storage.repository")


class StatsRepository:
    """Thread-safe SQLite repository for aggregated cursor and application analytics."""

    def __init__(self, db_manager: DatabaseManager) -> None:
        self._db = db_manager
        self._write_lock = threading.Lock()

    def initialize(self) -> list[int]:
        """Initialize schema and apply pending migrations."""
        with self._write_lock:
            return apply_migrations(self._db)

    def check_health(self) -> tuple[bool, str]:
        """Return database health status."""
        return self._db.check_health()

    def flush_delta(self, delta: MetricsDelta) -> None:
        """Atomically persist accumulated daily, hourly, and application deltas."""
        if delta.is_empty():
            return

        with self._write_lock:
            with self._db.transaction() as conn:
                for day, d in delta.daily.items():
                    conn.execute(
                        """
                        INSERT INTO daily_stats (
                            date,
                            total_distance_px,
                            total_left_clicks,
                            total_right_clicks,
                            total_middle_clicks,
                            total_scroll_events,
                            total_scroll_delta,
                            active_time_seconds,
                            idle_time_seconds,
                            movement_event_count
                        )
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                        ON CONFLICT(date) DO UPDATE SET
                            total_distance_px = total_distance_px + excluded.total_distance_px,
                            total_left_clicks = total_left_clicks + excluded.total_left_clicks,
                            total_right_clicks = total_right_clicks + excluded.total_right_clicks,
                            total_middle_clicks = total_middle_clicks + excluded.total_middle_clicks,
                            total_scroll_events = total_scroll_events + excluded.total_scroll_events,
                            total_scroll_delta = total_scroll_delta + excluded.total_scroll_delta,
                            active_time_seconds = active_time_seconds + excluded.active_time_seconds,
                            idle_time_seconds = idle_time_seconds + excluded.idle_time_seconds,
                            movement_event_count = movement_event_count + excluded.movement_event_count;
                        """,
                        (
                            day.isoformat(),
                            d.distance_px,
                            d.left_clicks,
                            d.right_clicks,
                            d.middle_clicks,
                            d.scroll_events,
                            d.scroll_delta,
                            d.active_time_seconds,
                            d.idle_time_seconds,
                            d.movement_event_count,
                        ),
                    )

                for (day, hour), h in delta.hourly.items():
                    conn.execute(
                        """
                        INSERT INTO hourly_stats (
                            date,
                            hour,
                            distance_px,
                            click_count,
                            scroll_events,
                            active_time_seconds,
                            idle_time_seconds
                        )
                        VALUES (?, ?, ?, ?, ?, ?, ?)
                        ON CONFLICT(date, hour) DO UPDATE SET
                            distance_px = distance_px + excluded.distance_px,
                            click_count = click_count + excluded.click_count,
                            scroll_events = scroll_events + excluded.scroll_events,
                            active_time_seconds = active_time_seconds + excluded.active_time_seconds,
                            idle_time_seconds = idle_time_seconds + excluded.idle_time_seconds;
                        """,
                        (
                            day.isoformat(),
                            hour,
                            h.distance_px,
                            h.click_count,
                            h.scroll_events,
                            h.active_time_seconds,
                            h.idle_time_seconds,
                        ),
                    )

                for (day, app_name, pid), app_d in delta.app_usage.items():
                    conn.execute(
                        """
                        INSERT INTO application_usage (
                            date,
                            application_name,
                            process_identifier,
                            executable_name,
                            foreground_duration_seconds,
                            active_mouse_duration_seconds,
                            distance_px,
                            click_count
                        )
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                        ON CONFLICT(date, application_name, process_identifier) DO UPDATE SET
                            executable_name = CASE
                                WHEN excluded.executable_name != '' THEN excluded.executable_name
                                ELSE executable_name
                            END,
                            foreground_duration_seconds = foreground_duration_seconds + excluded.foreground_duration_seconds,
                            active_mouse_duration_seconds = active_mouse_duration_seconds + excluded.active_mouse_duration_seconds,
                            distance_px = distance_px + excluded.distance_px,
                            click_count = click_count + excluded.click_count;
                        """,
                        (
                            day.isoformat(),
                            app_name,
                            pid,
                            app_d.executable_name,
                            app_d.foreground_duration_seconds,
                            app_d.active_mouse_duration_seconds,
                            app_d.distance_px,
                            app_d.click_count,
                        ),
                    )

    def record_monitor_configuration(
        self,
        monitors: list[MonitorInfo],
        detected_at: str,
    ) -> None:
        """Persist a snapshot of detected monitor geometry."""
        if not monitors:
            return
        with self._write_lock:
            with self._db.transaction() as conn:
                conn.executemany(
                    """
                    INSERT INTO monitor_configurations (
                        monitor_identifier,
                        resolution_width,
                        resolution_height,
                        monitor_position_x,
                        monitor_position_y,
                        primary_monitor,
                        scale_percent,
                        detected_at
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?);
                    """,
                    [
                        (
                            m.identifier,
                            m.resolution_width,
                            m.resolution_height,
                            m.monitor_position_x,
                            m.monitor_position_y,
                            1 if m.primary_monitor else 0,
                            m.scale_percent,
                            detected_at,
                        )
                        for m in monitors
                    ],
                )

    def get_daily_summary(self, day: date) -> DailyStats:
        """Fetch aggregated statistics for a single date (returning zeros if absent)."""
        with self._db.connection() as conn:
            row = conn.execute(
                "SELECT * FROM daily_stats WHERE date = ?;",
                (day.isoformat(),),
            ).fetchone()
        if row is None:
            return DailyStats(date=day)
        return self._row_to_daily_stats(row)

    def get_range_summary(self, start_date: date, end_date: date) -> list[DailyStats]:
        """Fetch daily statistics rows ordered ascending between start_date and end_date inclusive."""
        with self._db.connection() as conn:
            rows = conn.execute(
                """
                SELECT * FROM daily_stats
                WHERE date >= ? AND date <= ?
                ORDER BY date ASC;
                """,
                (start_date.isoformat(), end_date.isoformat()),
            ).fetchall()
        return [self._row_to_daily_stats(row) for row in rows]

    def get_hourly_stats(self, day: date) -> list[HourlyStats]:
        """Fetch hourly buckets for a given date ordered by hour ascending."""
        with self._db.connection() as conn:
            rows = conn.execute(
                """
                SELECT * FROM hourly_stats
                WHERE date = ?
                ORDER BY hour ASC;
                """,
                (day.isoformat(),),
            ).fetchall()
        return [
            HourlyStats(
                date=date.fromisoformat(row["date"]),
                hour=int(row["hour"]),
                distance_px=float(row["distance_px"]),
                click_count=int(row["click_count"]),
                scroll_events=int(row["scroll_events"]),
                active_time_seconds=float(row["active_time_seconds"]),
                idle_time_seconds=float(row["idle_time_seconds"]),
            )
            for row in rows
        ]

    def get_application_usage(
        self,
        start_date: date,
        end_date: date,
    ) -> list[AppUsageStats]:
        """Fetch application usage rows summed per application over a date range."""
        with self._db.connection() as conn:
            rows = conn.execute(
                """
                SELECT
                    ? AS date,
                    application_name,
                    MAX(process_identifier) AS process_identifier,
                    MAX(executable_name) AS executable_name,
                    SUM(foreground_duration_seconds) AS foreground_duration_seconds,
                    SUM(active_mouse_duration_seconds) AS active_mouse_duration_seconds,
                    SUM(distance_px) AS distance_px,
                    SUM(click_count) AS click_count
                FROM application_usage
                WHERE date >= ? AND date <= ?
                GROUP BY application_name
                ORDER BY foreground_duration_seconds DESC;
                """,
                (end_date.isoformat(), start_date.isoformat(), end_date.isoformat()),
            ).fetchall()
        return [
            AppUsageStats(
                date=date.fromisoformat(row["date"]),
                application_name=str(row["application_name"]),
                process_identifier=int(row["process_identifier"]),
                executable_name=str(row["executable_name"]),
                foreground_duration_seconds=float(row["foreground_duration_seconds"]),
                active_mouse_duration_seconds=float(row["active_mouse_duration_seconds"]),
                distance_px=float(row["distance_px"]),
                click_count=int(row["click_count"]),
            )
            for row in rows
        ]

    def get_latest_monitor_configurations(self) -> list[MonitorInfo]:
        """Return the most recently recorded monitor configuration snapshot."""
        with self._db.connection() as conn:
            latest = conn.execute(
                "SELECT MAX(detected_at) AS detected_at FROM monitor_configurations;"
            ).fetchone()
            if latest is None or latest["detected_at"] is None:
                return []
            rows = conn.execute(
                """
                SELECT * FROM monitor_configurations
                WHERE detected_at = ?
                ORDER BY primary_monitor DESC, id ASC;
                """,
                (latest["detected_at"],),
            ).fetchall()
        return [
            MonitorInfo(
                identifier=str(row["monitor_identifier"]),
                resolution_width=int(row["resolution_width"]),
                resolution_height=int(row["resolution_height"]),
                monitor_position_x=int(row["monitor_position_x"]),
                monitor_position_y=int(row["monitor_position_y"]),
                primary_monitor=bool(row["primary_monitor"]),
                scale_percent=int(row["scale_percent"]) if row["scale_percent"] is not None else None,
            )
            for row in rows
        ]

    def export_csv(self, output_dir: Path) -> list[Path]:
        """Export daily, hourly, application usage, and monitor tables as CSV files."""
        output_dir.mkdir(parents=True, exist_ok=True)
        tables = (
            "daily_stats",
            "hourly_stats",
            "application_usage",
            "monitor_configurations",
        )
        exported: list[Path] = []
        with self._db.connection() as conn:
            for table in tables:
                cursor = conn.execute(f"SELECT * FROM {table};")
                columns = [desc[0] for desc in cursor.description]
                out_file = output_dir / f"{table}.csv"
                with out_file.open("w", newline="", encoding="utf-8") as handle:
                    writer = csv.writer(handle)
                    writer.writerow(columns)
                    for row in cursor.fetchall():
                        writer.writerow([row[col] for col in columns])
                exported.append(out_file)
        return exported

    def apply_retention(self, retention_days: int, today: date | None = None) -> int:
        """Delete records older than ``retention_days``. Returns deleted row count."""
        if retention_days <= 0:
            return 0
        ref_date = today or date.today()
        cutoff = (ref_date - timedelta(days=retention_days)).isoformat()
        deleted = 0
        with self._write_lock:
            with self._db.transaction() as conn:
                for table in ("daily_stats", "hourly_stats", "application_usage"):
                    cur = conn.execute(f"DELETE FROM {table} WHERE date < ?;", (cutoff,))
                    deleted += cur.rowcount
        return deleted

    def clear_all_data(self) -> None:
        """Delete all collected activity records while preserving schema migrations."""
        with self._write_lock:
            with self._db.transaction() as conn:
                conn.execute("DELETE FROM daily_stats;")
                conn.execute("DELETE FROM hourly_stats;")
                conn.execute("DELETE FROM application_usage;")
                conn.execute("DELETE FROM monitor_configurations;")

    @staticmethod
    def _row_to_daily_stats(row: sqlite3.Row) -> DailyStats:
        return DailyStats(
            date=date.fromisoformat(row["date"]),
            total_distance_px=float(row["total_distance_px"]),
            total_left_clicks=int(row["total_left_clicks"]),
            total_right_clicks=int(row["total_right_clicks"]),
            total_middle_clicks=int(row["total_middle_clicks"]),
            total_scroll_events=int(row["total_scroll_events"]),
            total_scroll_delta=int(row["total_scroll_delta"]),
            active_time_seconds=float(row["active_time_seconds"]),
            idle_time_seconds=float(row["idle_time_seconds"]),
            movement_event_count=int(row["movement_event_count"]),
        )
