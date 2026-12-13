"""Mouse activity and idle state machine with exact hourly and midnight accounting."""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass
from datetime import date, datetime, timedelta

from mousepulse.core.models import ActivityState


@dataclass(frozen=True)
class ActivitySegment:
    """Accounted active and idle seconds attributed to a single (date, hour) bucket."""

    day: date
    hour: int
    active_seconds: float = 0.0
    idle_seconds: float = 0.0


def split_interval_by_hour(
    start_ts: float,
    end_ts: float,
) -> Iterator[tuple[date, int, float]]:
    """Split a Unix-epoch interval ``[start_ts, end_ts]`` across local hour and date boundaries."""
    if end_ts <= start_ts:
        return

    cursor = datetime.fromtimestamp(start_ts)
    end_dt = datetime.fromtimestamp(end_ts)

    while cursor < end_dt:
        next_hour = cursor.replace(minute=0, second=0, microsecond=0) + timedelta(hours=1)
        chunk_end = end_dt if end_dt <= next_hour else next_hour
        seconds = (chunk_end - cursor).total_seconds()
        if seconds > 0.0:
            yield cursor.date(), cursor.hour, seconds
        cursor = chunk_end


class ActivityStateMachine:
    """Tracks mouse-active vs. idle durations across running, paused, sleep, and lock states.

    Note: ``ACTIVE`` indicates recent pointer/click/scroll input within ``idle_threshold_seconds``;
    it measures mouse usage time, not human productivity.
    """

    def __init__(self, idle_threshold_seconds: float = 60.0) -> None:
        self._idle_threshold = max(1.0, float(idle_threshold_seconds))
        self._state = ActivityState.PAUSED
        self._suspend_reasons: set[str] = set()
        self._tracking_active = False
        self._last_accounted_ts: float | None = None
        self._last_activity_ts: float | None = None

    @property
    def state(self) -> ActivityState:
        return self._state

    @property
    def idle_threshold_seconds(self) -> float:
        return self._idle_threshold

    def set_idle_threshold(self, seconds: float) -> None:
        """Update the idle threshold in seconds (minimum 1s)."""
        self._idle_threshold = max(1.0, float(seconds))

    def start_tracking(self, now_ts: float) -> list[ActivitySegment]:
        """Begin or resume tracking; starts in IDLE until the first mouse event arrives."""
        segments = self.advance_to(now_ts)
        self._tracking_active = True
        if not self._suspend_reasons:
            self._state = ActivityState.IDLE
        else:
            self._state = ActivityState.SUSPENDED
        self._last_accounted_ts = now_ts
        self._last_activity_ts = None
        return segments

    def pause_tracking(self, now_ts: float) -> list[ActivitySegment]:
        """Account remaining time up to ``now_ts`` and transition to PAUSED."""
        segments = self.advance_to(now_ts)
        self._tracking_active = False
        self._state = ActivityState.PAUSED
        self._last_accounted_ts = now_ts
        self._last_activity_ts = None
        return segments

    def suspend(self, now_ts: float, reason: str = "system") -> list[ActivitySegment]:
        """Account remaining time up to ``now_ts`` and enter SUSPENDED (sleep or lock)."""
        segments = self.advance_to(now_ts)
        self._suspend_reasons.add(reason)
        if self._tracking_active:
            self._state = ActivityState.SUSPENDED
        self._last_accounted_ts = now_ts
        self._last_activity_ts = None
        return segments

    def resume_from_suspend(self, now_ts: float, reason: str = "system") -> list[ActivitySegment]:
        """Leave SUSPENDED when all suspend reasons clear and return to IDLE or PAUSED."""
        self._suspend_reasons.discard(reason)
        if not self._suspend_reasons:
            self._last_accounted_ts = now_ts
            self._last_activity_ts = None
            self._state = ActivityState.IDLE if self._tracking_active else ActivityState.PAUSED
        return []

    def record_activity(self, event_ts: float) -> list[ActivitySegment]:
        """Advance time to ``event_ts`` and mark the user as ACTIVE."""
        if not self._tracking_active or self._state in (
            ActivityState.PAUSED,
            ActivityState.SUSPENDED,
        ):
            return []

        effective_ts = event_ts
        if self._last_accounted_ts is not None and effective_ts < self._last_accounted_ts:
            effective_ts = self._last_accounted_ts

        segments = self.advance_to(effective_ts)
        self._state = ActivityState.ACTIVE
        self._last_activity_ts = effective_ts
        self._last_accounted_ts = effective_ts
        return segments

    def advance_to(self, now_ts: float) -> list[ActivitySegment]:
        """Advance the clock to ``now_ts`` and return accounted active/idle segments."""
        if self._last_accounted_ts is None:
            self._last_accounted_ts = now_ts
            return []

        if now_ts <= self._last_accounted_ts:
            return []

        start_ts = self._last_accounted_ts
        self._last_accounted_ts = now_ts

        if not self._tracking_active or self._state in (
            ActivityState.PAUSED,
            ActivityState.SUSPENDED,
        ):
            return []

        segments: list[ActivitySegment] = []

        if self._state == ActivityState.ACTIVE and self._last_activity_ts is not None:
            idle_deadline = self._last_activity_ts + self._idle_threshold
            if now_ts <= idle_deadline:
                for day, hour, secs in split_interval_by_hour(start_ts, now_ts):
                    segments.append(ActivitySegment(day=day, hour=hour, active_seconds=secs))
            else:
                if idle_deadline > start_ts:
                    for day, hour, secs in split_interval_by_hour(start_ts, idle_deadline):
                        segments.append(ActivitySegment(day=day, hour=hour, active_seconds=secs))
                idle_start = max(start_ts, idle_deadline)
                for day, hour, secs in split_interval_by_hour(idle_start, now_ts):
                    segments.append(ActivitySegment(day=day, hour=hour, idle_seconds=secs))
                self._state = ActivityState.IDLE
        else:
            for day, hour, secs in split_interval_by_hour(start_ts, now_ts):
                segments.append(ActivitySegment(day=day, hour=hour, idle_seconds=secs))

        return segments
