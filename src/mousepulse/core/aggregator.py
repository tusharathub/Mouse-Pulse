"""In-memory event processing and batch metric aggregation."""

from __future__ import annotations

import threading
from datetime import date, datetime

from mousepulse.core.activity import ActivitySegment, ActivityStateMachine
from mousepulse.core.distance import DistanceCalculator
from mousepulse.core.models import (
    ActivityState,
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
    ) -> None:
        """Accumulate a single processed mouse event into daily and hourly buckets."""
        day = event_dt.date()
        hour = event_dt.hour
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

            etype = event.event_type
            if etype == MouseEventType.MOVE:
                daily.distance_px += distance_px
                daily.movement_event_count += 1
                hourly.distance_px += distance_px
            elif etype == MouseEventType.LEFT_DOWN:
                daily.left_clicks += 1
                hourly.click_count += 1
            elif etype == MouseEventType.RIGHT_DOWN:
                daily.right_clicks += 1
                hourly.click_count += 1
            elif etype == MouseEventType.MIDDLE_DOWN:
                daily.middle_clicks += 1
                hourly.click_count += 1
            elif etype in (MouseEventType.WHEEL_V, MouseEventType.WHEEL_H):
                daily.scroll_events += 1
                daily.scroll_delta += abs(event.wheel_delta)
                hourly.scroll_events += 1

            self._pending_event_count += 1

    def record_activity_segments(self, segments: list[ActivitySegment]) -> None:
        """Accumulate active and idle time segments into daily and hourly buckets."""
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
                target_a = self._delta.app_usage.setdefault(key, a)
                if target_a is not a:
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

    @property
    def activity_state(self) -> ActivityState:
        with self._activity_lock:
            return self.activity_machine.state

    def set_idle_threshold(self, seconds: float) -> None:
        with self._activity_lock:
            self.activity_machine.set_idle_threshold(seconds)

    def reset_anchor(self) -> None:
        """Reset distance baseline on discontinuity boundaries."""
        with self._distance_lock:
            self.distance_calculator.reset_anchor()

    def start_activity(self, now_ts: float) -> None:
        with self._activity_lock:
            segments = self.activity_machine.start_tracking(now_ts)
        self.buffer.record_activity_segments(segments)

    def pause_activity(self, now_ts: float) -> None:
        with self._activity_lock:
            segments = self.activity_machine.pause_tracking(now_ts)
        self.buffer.record_activity_segments(segments)

    def suspend_activity(self, now_ts: float, reason: str = "system") -> None:
        with self._activity_lock:
            segments = self.activity_machine.suspend(now_ts, reason=reason)
        self.buffer.record_activity_segments(segments)

    def resume_activity(self, now_ts: float, reason: str = "system") -> None:
        with self._activity_lock:
            segments = self.activity_machine.resume_from_suspend(now_ts, reason=reason)
        self.buffer.record_activity_segments(segments)

    def tick_activity(self, now_ts: float) -> None:
        with self._activity_lock:
            segments = self.activity_machine.advance_to(now_ts)
        self.buffer.record_activity_segments(segments)

    def process_event(self, event: RawMouseEvent) -> float:
        """Process a single mouse event and return the incremental distance in pixels."""
        if self.ignore_injected and event.injected:
            return 0.0

        distance_px = 0.0
        if event.event_type == MouseEventType.MOVE:
            with self._distance_lock:
                distance_px = self.distance_calculator.process_position(event.x, event.y)

        event_ts = event.timestamp_ms / 1000.0
        with self._activity_lock:
            segments = self.activity_machine.record_activity(event_ts)

        event_dt = datetime.fromtimestamp(event_ts)
        self.buffer.record_event(event, distance_px, event_dt)
        self.buffer.record_activity_segments(segments)
        return distance_px
