"""In-memory event processing and batch metric aggregation."""

from __future__ import annotations

import threading
from datetime import date, datetime, timedelta

from mousepulse.core.activity import ActivitySegment, ActivityStateMachine
from mousepulse.core.distance import DistanceCalculator
from mousepulse.core.models import (
    ActivityState,
    AppIdentity,
    AppUsageDelta,
    AppUsageStats,
    DailyDelta,
    DailyStats,
    HourlyDelta,
    HourlyStats,
    MetricsDelta,
    MouseEventType,
    RawMouseEvent,
)


class PendingMetricsBuffer:
    """Thread-safe in-memory accumulator for daily and hourly metric increments."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._delta = MetricsDelta()
        self._pending_event_count = 0

    @property
    def pending_event_count(self) -> int:
        with self._lock:
            return self._pending_event_count

    def has_pending_data(self) -> bool:
        """Return True if any mouse events or active/idle time increments are buffered."""
        with self._lock:
            return not self._delta.is_empty()

    def record_event(
        self,
        event: RawMouseEvent,
        distance_px: float,
        event_dt: datetime,
        app: AppIdentity | None = None,
    ) -> None:
        """Accumulate a single processed mouse event into daily, hourly, and app buckets."""
        self.record_event_bucket(event, distance_px, event_dt.date(), event_dt.hour, app=app)

    def record_event_bucket(
        self,
        event: RawMouseEvent,
        distance_px: float,
        day: date,
        hour: int,
        app: AppIdentity | None = None,
    ) -> None:
        """Accumulate a mouse event directly into a pre-resolved ``(day, hour)`` bucket."""
        hour_key = (day, hour)

        with self._lock:
            daily = self._delta.daily.get(day)
            if daily is None:
                daily = DailyDelta()
                self._delta.daily[day] = daily

            hourly = self._delta.hourly.get(hour_key)
            if hourly is None:
                hourly = HourlyDelta()
                self._delta.hourly[hour_key] = hourly

            app_delta: AppUsageDelta | None = None
            if app is not None:
                app_key = (day, app.application_name, app.process_identifier)
                app_delta = self._delta.app_usage.get(app_key)
                if app_delta is None:
                    app_delta = AppUsageDelta(executable_name=app.executable_name)
                    self._delta.app_usage[app_key] = app_delta
                elif app.executable_name and not app_delta.executable_name:
                    app_delta.executable_name = app.executable_name

            etype = event.event_type
            if etype == MouseEventType.MOVE:
                daily.distance_px += distance_px
                daily.movement_event_count += 1
                hourly.distance_px += distance_px
                if app_delta is not None:
                    app_delta.distance_px += distance_px
            elif etype == MouseEventType.LEFT_DOWN:
                daily.left_clicks += 1
                hourly.click_count += 1
                if app_delta is not None:
                    app_delta.click_count += 1
            elif etype == MouseEventType.RIGHT_DOWN:
                daily.right_clicks += 1
                hourly.click_count += 1
                if app_delta is not None:
                    app_delta.click_count += 1
            elif etype == MouseEventType.MIDDLE_DOWN:
                daily.middle_clicks += 1
                hourly.click_count += 1
                if app_delta is not None:
                    app_delta.click_count += 1
            elif etype in (MouseEventType.WHEEL_V, MouseEventType.WHEEL_H):
                daily.scroll_events += 1
                daily.scroll_delta += abs(event.wheel_delta)
                hourly.scroll_events += 1

            self._pending_event_count += 1

    def record_activity_segments(
        self,
        segments: list[ActivitySegment],
        app: AppIdentity | None = None,
    ) -> None:
        """Accumulate active and idle time segments into daily, hourly, and app buckets."""
        if not segments:
            return
        with self._lock:
            for seg in segments:
                if seg.active_seconds <= 0.0 and seg.idle_seconds <= 0.0:
                    continue
                daily = self._delta.daily.get(seg.day)
                if daily is None:
                    daily = DailyDelta()
                    self._delta.daily[seg.day] = daily
                daily.active_time_seconds += seg.active_seconds
                daily.idle_time_seconds += seg.idle_seconds

                hourly = self._delta.hourly.get((seg.day, seg.hour))
                if hourly is None:
                    hourly = HourlyDelta()
                    self._delta.hourly[(seg.day, seg.hour)] = hourly
                hourly.active_time_seconds += seg.active_seconds
                hourly.idle_time_seconds += seg.idle_seconds

                if app is not None:
                    fg_secs = seg.active_seconds + seg.idle_seconds
                    app_key = (seg.day, app.application_name, app.process_identifier)
                    app_delta = self._delta.app_usage.get(app_key)
                    if app_delta is None:
                        app_delta = AppUsageDelta(executable_name=app.executable_name)
                        self._delta.app_usage[app_key] = app_delta
                    elif app.executable_name and not app_delta.executable_name:
                        app_delta.executable_name = app.executable_name
                    app_delta.foreground_duration_seconds += fg_secs
                    app_delta.active_mouse_duration_seconds += seg.active_seconds

    def snapshot_daily_pending(self, day: date) -> DailyStats:
        """Return a snapshot of un-flushed increments for ``day``."""
        with self._lock:
            d = self._delta.daily.get(day)
            if d is None:
                return DailyStats(date=day)
            return DailyStats(
                date=day,
                total_distance_px=d.distance_px,
                total_left_clicks=d.left_clicks,
                total_right_clicks=d.right_clicks,
                total_middle_clicks=d.middle_clicks,
                total_scroll_events=d.scroll_events,
                total_scroll_delta=d.scroll_delta,
                active_time_seconds=d.active_time_seconds,
                idle_time_seconds=d.idle_time_seconds,
                movement_event_count=d.movement_event_count,
            )

    def snapshot_hourly_pending(self, day: date) -> dict[int, HourlyStats]:
        """Return un-flushed hourly increments keyed by hour (0..23) for ``day``."""
        with self._lock:
            result: dict[int, HourlyStats] = {}
            for (bucket_day, hour), h in self._delta.hourly.items():
                if bucket_day != day:
                    continue
                result[hour] = HourlyStats(
                    date=day,
                    hour=hour,
                    distance_px=h.distance_px,
                    click_count=h.click_count,
                    scroll_events=h.scroll_events,
                    active_time_seconds=h.active_time_seconds,
                    idle_time_seconds=h.idle_time_seconds,
                )
            return result

    def snapshot_app_usage_pending(
        self,
        start_date: date,
        end_date: date,
    ) -> dict[str, AppUsageStats]:
        """Return un-flushed application usage summed by application name over ``[start_date, end_date]``."""
        with self._lock:
            grouped: dict[str, dict[str, object]] = {}
            for (day, app_name, pid), app_d in self._delta.app_usage.items():
                if day < start_date or day > end_date:
                    continue
                entry = grouped.get(app_name)
                if entry is None:
                    grouped[app_name] = {
                        "pid": pid,
                        "exe": app_d.executable_name,
                        "fg": app_d.foreground_duration_seconds,
                        "active": app_d.active_mouse_duration_seconds,
                        "dist": app_d.distance_px,
                        "clicks": app_d.click_count,
                    }
                else:
                    entry["pid"] = max(int(entry["pid"]), pid)
                    if app_d.executable_name:
                        entry["exe"] = app_d.executable_name
                    entry["fg"] = float(entry["fg"]) + app_d.foreground_duration_seconds
                    entry["active"] = float(entry["active"]) + app_d.active_mouse_duration_seconds
                    entry["dist"] = float(entry["dist"]) + app_d.distance_px
                    entry["clicks"] = int(entry["clicks"]) + app_d.click_count

            return {
                app_name: AppUsageStats(
                    date=end_date,
                    application_name=app_name,
                    process_identifier=int(vals["pid"]),
                    executable_name=str(vals["exe"]),
                    foreground_duration_seconds=float(vals["fg"]),
                    active_mouse_duration_seconds=float(vals["active"]),
                    distance_px=float(vals["dist"]),
                    click_count=int(vals["clicks"]),
                )
                for app_name, vals in grouped.items()
            }

    def drain_delta(self) -> MetricsDelta:
        """Atomically swap out the pending batch for persistence and reset counters."""
        with self._lock:
            drained = self._delta
            self._delta = MetricsDelta()
            self._pending_event_count = 0
            return drained

    def restore_delta(self, delta: MetricsDelta) -> None:
        """Merge a previously drained delta back into the buffer after a failed flush."""
        if delta.is_empty():
            return
        with self._lock:
            for day, d in delta.daily.items():
                target = self._delta.daily.setdefault(day, DailyDelta())
                target.distance_px += d.distance_px
                target.left_clicks += d.left_clicks
                target.right_clicks += d.right_clicks
                target.middle_clicks += d.middle_clicks
                target.scroll_events += d.scroll_events
                target.scroll_delta += d.scroll_delta
                target.active_time_seconds += d.active_time_seconds
                target.idle_time_seconds += d.idle_time_seconds
                target.movement_event_count += d.movement_event_count
                self._pending_event_count += (
                    d.movement_event_count
                    + d.left_clicks
                    + d.right_clicks
                    + d.middle_clicks
                    + d.scroll_events
                )

            for key, h in delta.hourly.items():
                target_h = self._delta.hourly.setdefault(key, HourlyDelta())
                target_h.distance_px += h.distance_px
                target_h.click_count += h.click_count
                target_h.scroll_events += h.scroll_events
                target_h.active_time_seconds += h.active_time_seconds
                target_h.idle_time_seconds += h.idle_time_seconds

            for key, a in delta.app_usage.items():
                target_a = self._delta.app_usage.get(key)
                if target_a is None:
                    self._delta.app_usage[key] = AppUsageDelta(
                        executable_name=a.executable_name,
                        foreground_duration_seconds=a.foreground_duration_seconds,
                        active_mouse_duration_seconds=a.active_mouse_duration_seconds,
                        distance_px=a.distance_px,
                        click_count=a.click_count,
                    )
                else:
                    if a.executable_name and not target_a.executable_name:
                        target_a.executable_name = a.executable_name
                    target_a.foreground_duration_seconds += a.foreground_duration_seconds
                    target_a.active_mouse_duration_seconds += a.active_mouse_duration_seconds
                    target_a.distance_px += a.distance_px
                    target_a.click_count += a.click_count


class EventProcessor:
    """Processes raw mouse events into pixel distances, activity states, and buffered deltas."""

    def __init__(
        self,
        distance_calculator: DistanceCalculator | None = None,
        buffer: PendingMetricsBuffer | None = None,
        activity_machine: ActivityStateMachine | None = None,
        *,
        ignore_injected: bool = False,
    ) -> None:
        self.distance_calculator = distance_calculator or DistanceCalculator()
        self.buffer = buffer or PendingMetricsBuffer()
        self.activity_machine = activity_machine or ActivityStateMachine()
        self.ignore_injected = ignore_injected
        self._distance_lock = threading.Lock()
        self._activity_lock = threading.Lock()
        self._current_app: AppIdentity | None = None
        self._cached_hour_start = 0.0
        self._cached_hour_end = -1.0
        self._cached_day = date.min
        self._cached_hour = 0

    def _resolve_day_hour(self, event_ts: float) -> tuple[date, int]:
        if self._cached_hour_start <= event_ts < self._cached_hour_end:
            return self._cached_day, self._cached_hour
        dt = datetime.fromtimestamp(event_ts)
        hour_start = dt.replace(minute=0, second=0, microsecond=0)
        next_hour = hour_start + timedelta(hours=1)
        self._cached_hour_start = hour_start.timestamp()
        self._cached_hour_end = min(self._cached_hour_start + 3600.0, next_hour.timestamp())
        self._cached_day = dt.date()
        self._cached_hour = dt.hour
        return self._cached_day, self._cached_hour

    @property
    def activity_state(self) -> ActivityState:
        with self._activity_lock:
            return self.activity_machine.state

    @property
    def current_app(self) -> AppIdentity | None:
        with self._activity_lock:
            return self._current_app

    def set_idle_threshold(self, seconds: float) -> None:
        with self._activity_lock:
            self.activity_machine.set_idle_threshold(seconds)

    def reset_anchor(self) -> None:
        """Reset distance baseline on discontinuity boundaries."""
        with self._distance_lock:
            self.distance_calculator.reset_anchor()

    def set_foreground_app(self, app: AppIdentity, now_ts: float) -> None:
        """Attribute elapsed time up to ``now_ts`` to the previous app before switching."""
        with self._activity_lock:
            if self._current_app == app:
                return
            prev_app = self._current_app
            segments = self.activity_machine.advance_to(now_ts)
            self._current_app = app
        self.buffer.record_activity_segments(segments, app=prev_app)

    def start_activity(self, now_ts: float, app: AppIdentity | None = None) -> None:
        with self._activity_lock:
            if app is not None:
                self._current_app = app
            prev_app = self._current_app
            segments = self.activity_machine.start_tracking(now_ts)
        self.buffer.record_activity_segments(segments, app=prev_app)

    def pause_activity(self, now_ts: float) -> None:
        with self._activity_lock:
            prev_app = self._current_app
            segments = self.activity_machine.pause_tracking(now_ts)
        self.buffer.record_activity_segments(segments, app=prev_app)

    def suspend_activity(self, now_ts: float, reason: str = "system") -> None:
        with self._activity_lock:
            prev_app = self._current_app
            segments = self.activity_machine.suspend(now_ts, reason=reason)
        self.buffer.record_activity_segments(segments, app=prev_app)

    def resume_activity(self, now_ts: float, reason: str = "system", app: AppIdentity | None = None) -> None:
        with self._activity_lock:
            if app is not None:
                self._current_app = app
            prev_app = self._current_app
            segments = self.activity_machine.resume_from_suspend(now_ts, reason=reason)
        self.buffer.record_activity_segments(segments, app=prev_app)

    def tick_activity(self, now_ts: float) -> None:
        with self._activity_lock:
            active_app = self._current_app
            segments = self.activity_machine.advance_to(now_ts)
        self.buffer.record_activity_segments(segments, app=active_app)

    def process_event(
        self,
        event: RawMouseEvent,
        app: AppIdentity | None = None,
    ) -> float:
        """Process a single mouse event and return the incremental distance in pixels."""
        if self.ignore_injected and event.injected:
            return 0.0

        distance_px = 0.0
        if event.event_type == MouseEventType.MOVE:
            with self._distance_lock:
                distance_px = self.distance_calculator.process_position(event.x, event.y)

        event_ts = event.timestamp_ms / 1000.0
        pre_segments: list[ActivitySegment] = []
        prev_app: AppIdentity | None = None
        with self._activity_lock:
            if app is not None and self._current_app != app:
                prev_app = self._current_app
                pre_segments = self.activity_machine.advance_to(event_ts)
                self._current_app = app
            active_app = self._current_app
            segments = self.activity_machine.record_activity(event_ts)

        day, hour = self._resolve_day_hour(event_ts)
        if pre_segments:
            self.buffer.record_activity_segments(pre_segments, app=prev_app)
        self.buffer.record_event_bucket(event, distance_px, day, hour, app=active_app)
        self.buffer.record_activity_segments(segments, app=active_app)
        return distance_px
