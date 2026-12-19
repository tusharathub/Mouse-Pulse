"""Unit tests for SQLite database, migrations, and repository CRUD operations."""

from __future__ import annotations

from datetime import date, timedelta
from pathlib import Path

from mousepulse.core.models import (
    AppUsageDelta,
    DailyDelta,
    HourlyDelta,
    MetricsDelta,
    MonitorInfo,
)
from mousepulse.storage.database import DatabaseManager
from mousepulse.storage.migrations import MIGRATIONS, get_applied_versions
from mousepulse.storage.repository import StatsRepository


def _make_repo(tmp_path: Path) -> tuple[DatabaseManager, StatsRepository]:
    db = DatabaseManager(tmp_path / "mousepulse.db")
    repo = StatsRepository(db)
    return db, repo


def test_migrations_are_idempotent_and_wal_enabled(tmp_path: Path) -> None:
    db, repo = _make_repo(tmp_path)

    applied_first = repo.initialize()
    applied_second = repo.initialize()

    assert applied_first == [m.version for m in MIGRATIONS]
    assert applied_second == []

    healthy, msg = repo.check_health()
    assert healthy is True
    assert "ok" in msg

    with db.connection() as conn:
        mode = conn.execute("PRAGMA journal_mode;").fetchone()[0]
        assert str(mode).lower() == "wal"
        versions = get_applied_versions(conn)
        assert versions == {1}


def test_flush_delta_accumulates_atomically(tmp_path: Path) -> None:
    _, repo = _make_repo(tmp_path)
    repo.initialize()

    day = date(2026, 12, 12)
    delta1 = MetricsDelta(
        daily={
            day: DailyDelta(
                distance_px=1200.5,
                left_clicks=10,
                right_clicks=2,
                middle_clicks=1,
                scroll_events=5,
                scroll_delta=600,
                active_time_seconds=45.0,
                idle_time_seconds=15.0,
                movement_event_count=200,
            )
        },
        hourly={
            (day, 14): HourlyDelta(
                distance_px=1200.5,
                click_count=13,
                scroll_events=5,
                active_time_seconds=45.0,
                idle_time_seconds=15.0,
            )
        },
        app_usage={
            (day, "Code.exe", 4242): AppUsageDelta(
                executable_name="Code.exe",
                foreground_duration_seconds=50.0,
                active_mouse_duration_seconds=35.0,
                distance_px=900.0,
                click_count=9,
            )
        },
    )
    delta2 = MetricsDelta(
        daily={
            day: DailyDelta(
                distance_px=300.0,
                left_clicks=4,
                active_time_seconds=10.0,
                movement_event_count=50,
            )
        },
        hourly={
            (day, 14): HourlyDelta(
                distance_px=300.0,
                click_count=4,
                active_time_seconds=10.0,
            )
        },
        app_usage={
            (day, "Code.exe", 4242): AppUsageDelta(
                executable_name="Code.exe",
                foreground_duration_seconds=10.0,
                active_mouse_duration_seconds=10.0,
                distance_px=300.0,
                click_count=4,
            )
        },
    )

    repo.flush_delta(delta1)
    repo.flush_delta(delta2)

    summary = repo.get_daily_summary(day)
    assert summary.total_distance_px == 1500.5
    assert summary.total_left_clicks == 14
    assert summary.total_right_clicks == 2
    assert summary.total_middle_clicks == 1
    assert summary.total_clicks == 17
    assert summary.total_scroll_events == 5
    assert summary.total_scroll_delta == 600
    assert summary.active_time_seconds == 55.0
    assert summary.idle_time_seconds == 15.0
    assert summary.movement_event_count == 250

    hourly = repo.get_hourly_stats(day)
    assert len(hourly) == 1
    assert hourly[0].hour == 14
    assert hourly[0].distance_px == 1500.5
    assert hourly[0].click_count == 17

    apps = repo.get_application_usage(day, day)
    assert len(apps) == 1
    assert apps[0].application_name == "Code.exe"
    assert apps[0].foreground_duration_seconds == 60.0
    assert apps[0].active_mouse_duration_seconds == 45.0


def test_monitors_export_retention_and_clear(tmp_path: Path) -> None:
    _, repo = _make_repo(tmp_path)
    repo.initialize()

    monitors = [
        MonitorInfo(
            identifier=r"\\.\DISPLAY1",
            resolution_width=2240,
            resolution_height=1400,
            monitor_position_x=0,
            monitor_position_y=0,
            primary_monitor=True,
            scale_percent=150,
        ),
        MonitorInfo(
            identifier=r"\\.\DISPLAY2",
            resolution_width=1920,
            resolution_height=1080,
            monitor_position_x=-1920,
            monitor_position_y=0,
            primary_monitor=False,
            scale_percent=100,
        ),
    ]
    repo.record_monitor_configuration(monitors, "2026-12-12T10:00:00+00:00")
    latest = repo.get_latest_monitor_configurations()
    assert len(latest) == 2
    assert latest[1].monitor_position_x == -1920

    old_day = date(2025, 1, 1)
    recent_day = date(2026, 12, 12)
    repo.flush_delta(MetricsDelta(daily={old_day: DailyDelta(distance_px=100.0)}))
    repo.flush_delta(MetricsDelta(daily={recent_day: DailyDelta(distance_px=200.0)}))

    exported = repo.export_csv(tmp_path / "exports")
    assert len(exported) == 4
    assert all(p.exists() for p in exported)

    deleted = repo.apply_retention(retention_days=30, today=recent_day)
    assert deleted >= 1
    assert repo.get_daily_summary(old_day).total_distance_px == 0.0
    assert repo.get_daily_summary(recent_day).total_distance_px == 200.0

    range_rows = repo.get_range_summary(recent_day - timedelta(days=1), recent_day)
    assert len(range_rows) == 1

    repo.clear_all_data()
    assert repo.get_daily_summary(recent_day).total_distance_px == 0.0
    assert repo.get_latest_monitor_configurations() == []
