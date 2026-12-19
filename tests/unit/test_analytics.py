"""Unit tests for Phase 6 daily/weekly/monthly analytics and gap-filling helpers."""

from __future__ import annotations

from datetime import date

import pytest

from mousepulse.core.analytics import (
    aggregate_monthly_reports,
    aggregate_weekly_reports,
    fill_missing_days,
    fill_missing_hours,
    format_duration,
)
from mousepulse.core.models import DailyStats, HourlyStats


def test_format_duration_variants() -> None:
    assert format_duration(0) == "0s"
    assert format_duration(45.4) == "45s"
    assert format_duration(125) == "2m 5s"
    assert format_duration(3665) == "1h 1m 5s"


def test_fill_missing_hours_and_days() -> None:
    day = date(2026, 12, 13)
    hourly = fill_missing_hours(
        [HourlyStats(date=day, hour=9, distance_px=500.0, click_count=12)],
        day,
    )
    assert len(hourly) == 24
    assert hourly[0].distance_px == 0.0
    assert hourly[9].distance_px == 500.0
    assert hourly[23].click_count == 0

    d1 = date(2026, 12, 10)
    d3 = date(2026, 12, 12)
    days = fill_missing_days([DailyStats(date=d1, total_distance_px=100.0)], d1, d3)
    assert [d.date for d in days] == [d1, date(2026, 12, 11), d3]
    assert days[0].total_distance_px == 100.0
    assert days[1].total_distance_px == 0.0
    assert fill_missing_days([], d3, d1) == []


def test_weekly_and_monthly_aggregations() -> None:
    rows = [
        DailyStats(
            date=date(2026, 11, 28),
            total_distance_px=1000.0,
            total_left_clicks=10,
            total_right_clicks=2,
            active_time_seconds=60.0,
        ),
        DailyStats(
            date=date(2026, 12, 7),
            total_distance_px=2000.0,
            total_left_clicks=20,
            total_middle_clicks=1,
            active_time_seconds=120.0,
            idle_time_seconds=30.0,
        ),
        DailyStats(
            date=date(2026, 12, 9),
            total_distance_px=4000.0,
            total_left_clicks=30,
            total_scroll_events=15,
            active_time_seconds=180.0,
        ),
    ]

    weekly = aggregate_weekly_reports(rows)
    assert len(weekly) == 2
    # Most recent week first (2026-W50: Dec 7 + Dec 9)
    assert weekly[0].days_tracked == 2
    assert weekly[0].total_distance_px == pytest.approx(6000.0)
    assert weekly[0].avg_daily_distance_px == pytest.approx(3000.0)
    assert weekly[0].total_clicks == 51
    assert weekly[0].total_scroll_events == 15

    monthly = aggregate_monthly_reports(rows)
    assert len(monthly) == 2
    assert monthly[0].period_label.startswith("2026-12")
    assert monthly[0].total_distance_px == pytest.approx(6000.0)
    assert monthly[1].period_label.startswith("2026-11")
    assert monthly[1].total_distance_px == pytest.approx(1000.0)
