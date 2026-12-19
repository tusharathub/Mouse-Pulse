"""Analytics aggregation helpers for daily, weekly, monthly, and hourly reports."""

from __future__ import annotations

from collections import defaultdict
from dataclasses import dataclass
from datetime import date, timedelta

from mousepulse.core.models import DailyStats, HourlyStats


@dataclass(frozen=True)
class PeriodReport:
    """Aggregated cursor and activity report across a week or month."""

    period_label: str
    start_date: date
    end_date: date
    days_tracked: int
    total_distance_px: float
    total_left_clicks: int
    total_right_clicks: int
    total_middle_clicks: int
    total_clicks: int
    total_scroll_events: int
    active_time_seconds: float
    idle_time_seconds: float

    @property
    def avg_daily_distance_px(self) -> float:
        return self.total_distance_px / self.days_tracked if self.days_tracked > 0 else 0.0


def format_duration(seconds: float) -> str:
    """Format seconds into a compact human-readable duration string."""
    total = max(0, int(round(seconds)))
    hours, rem = divmod(total, 3600)
    minutes, secs = divmod(rem, 60)
    if hours > 0:
        return f"{hours}h {minutes}m {secs}s"
    if minutes > 0:
        return f"{minutes}m {secs}s"
    return f"{secs}s"


def fill_missing_hours(hourly: list[HourlyStats], day: date) -> list[HourlyStats]:
    """Return a contiguous 24-element list covering hours 0..23 for ``day``."""
    by_hour = {h.hour: h for h in hourly}
    return [
        by_hour.get(hour, HourlyStats(date=day, hour=hour))
        for hour in range(24)
    ]


def fill_missing_days(
    daily: list[DailyStats],
    start_date: date,
    end_date: date,
) -> list[DailyStats]:
    """Return a contiguous list of DailyStats for every date in ``[start_date, end_date]``."""
    if end_date < start_date:
        return []
    by_day = {d.date: d for d in daily}
    result: list[DailyStats] = []
    cursor = start_date
    while cursor <= end_date:
        result.append(by_day.get(cursor, DailyStats(date=cursor)))
        cursor += timedelta(days=1)
    return result


def _build_period_report(label: str, rows: list[DailyStats]) -> PeriodReport:
    ordered = sorted(rows, key=lambda r: r.date)
    left = sum(r.total_left_clicks for r in ordered)
    right = sum(r.total_right_clicks for r in ordered)
    middle = sum(r.total_middle_clicks for r in ordered)
    return PeriodReport(
        period_label=label,
        start_date=ordered[0].date,
        end_date=ordered[-1].date,
        days_tracked=len(ordered),
        total_distance_px=sum(r.total_distance_px for r in ordered),
        total_left_clicks=left,
        total_right_clicks=right,
        total_middle_clicks=middle,
        total_clicks=left + right + middle,
        total_scroll_events=sum(r.total_scroll_events for r in ordered),
        active_time_seconds=sum(r.active_time_seconds for r in ordered),
        idle_time_seconds=sum(r.idle_time_seconds for r in ordered),
    )


def aggregate_weekly_reports(daily_rows: list[DailyStats]) -> list[PeriodReport]:
    """Group daily stats by ISO calendar week (most recent first)."""
    if not daily_rows:
        return []
    buckets: dict[tuple[int, int], list[DailyStats]] = defaultdict(list)
    for row in daily_rows:
        iso_year, iso_week, _ = row.date.isocalendar()
        buckets[(iso_year, iso_week)].append(row)

    reports: list[PeriodReport] = []
    for (iso_year, iso_week), rows in sorted(buckets.items(), reverse=True):
        monday = date.fromisocalendar(iso_year, iso_week, 1)
        sunday = monday + timedelta(days=6)
        label = f"{iso_year}-W{iso_week:02d} ({monday.strftime('%b %d')}–{sunday.strftime('%b %d')})"
        reports.append(_build_period_report(label, rows))
    return reports


def aggregate_monthly_reports(daily_rows: list[DailyStats]) -> list[PeriodReport]:
    """Group daily stats by calendar month (most recent first)."""
    if not daily_rows:
        return []
    buckets: dict[tuple[int, int], list[DailyStats]] = defaultdict(list)
    for row in daily_rows:
        buckets[(row.date.year, row.date.month)].append(row)

    reports: list[PeriodReport] = []
    for (year, month), rows in sorted(buckets.items(), reverse=True):
        label = date(year, month, 1).strftime("%Y-%m (%B)")
        reports.append(_build_period_report(label, rows))
    return reports
