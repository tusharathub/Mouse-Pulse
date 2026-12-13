"""Unit tests for ActivityStateMachine and hourly/midnight interval splitting."""

from __future__ import annotations

from datetime import datetime

import pytest

from mousepulse.core.activity import ActivityStateMachine, split_interval_by_hour
from mousepulse.core.models import ActivityState


def _ts(year: int, month: int, day: int, hour: int, minute: int, second: int = 0) -> float:
    return datetime(year, month, day, hour, minute, second).timestamp()


def test_split_interval_by_hour_handles_midnight_rollover() -> None:
    start = _ts(2026, 12, 12, 23, 59, 30)
    end = _ts(2026, 12, 13, 0, 1, 30)

    chunks = list(split_interval_by_hour(start, end))
    assert len(chunks) == 2
    assert chunks[0] == (datetime(2026, 12, 12).date(), 23, pytest.approx(30.0))
    assert chunks[1] == (datetime(2026, 12, 13).date(), 0, pytest.approx(90.0))


def test_activity_state_machine_active_to_idle_transition() -> None:
    sm = ActivityStateMachine(idle_threshold_seconds=60.0)
    assert sm.state == ActivityState.PAUSED

    t0 = _ts(2026, 12, 13, 10, 0, 0)
    assert sm.start_tracking(t0) == []
    assert sm.state == ActivityState.IDLE

    # 10s of initial idle before first mouse move
    segs = sm.record_activity(t0 + 10.0)
    assert sm.state == ActivityState.ACTIVE
    assert sum(s.idle_seconds for s in segs) == pytest.approx(10.0)
    assert sum(s.active_seconds for s in segs) == pytest.approx(0.0)

    # 40s later: still ACTIVE
    segs = sm.advance_to(t0 + 50.0)
    assert sm.state == ActivityState.ACTIVE
    assert sum(s.active_seconds for s in segs) == pytest.approx(40.0)

    # Advance to t0 + 100s (90s after last activity at t0 + 10s):
    # 20s remaining to reach 60s threshold -> active; remaining 30s -> idle.
    segs = sm.advance_to(t0 + 100.0)
    assert sm.state == ActivityState.IDLE
    assert sum(s.active_seconds for s in segs) == pytest.approx(20.0)
    assert sum(s.idle_seconds for s in segs) == pytest.approx(30.0)


def test_paused_and_suspended_periods_are_excluded_and_idempotent() -> None:
    sm = ActivityStateMachine(idle_threshold_seconds=60.0)
    t0 = _ts(2026, 12, 13, 11, 0, 0)

    sm.start_tracking(t0)
    sm.record_activity(t0)
    segs_before_pause = sm.pause_tracking(t0 + 25.0)
    assert sm.state == ActivityState.PAUSED
    assert sum(s.active_seconds for s in segs_before_pause) == pytest.approx(25.0)

    # Advancing clock while PAUSED records zero active or idle time.
    assert sm.advance_to(t0 + 600.0) == []
    assert sm.record_activity(t0 + 601.0) == []

    # Resume, trigger activity, then lock + sleep concurrently.
    sm.start_tracking(t0 + 700.0)
    sm.record_activity(t0 + 700.0)
    segs_before_lock = sm.suspend(t0 + 720.0, reason="lock")
    assert sum(s.active_seconds for s in segs_before_lock) == pytest.approx(20.0)
    assert sm.state == ActivityState.SUSPENDED

    assert sm.suspend(t0 + 800.0, reason="sleep") == []
    # Multiple sleep-resume broadcasts must be idempotent and stay SUSPENDED while locked.
    sm.resume_from_suspend(t0 + 1800.0, reason="sleep")
    sm.resume_from_suspend(t0 + 1801.0, reason="sleep")
    assert sm.state == ActivityState.SUSPENDED
    assert sm.advance_to(t0 + 1900.0) == []

    # Unlocking clears the final suspend reason and transitions to IDLE.
    sm.resume_from_suspend(t0 + 2000.0, reason="lock")
    assert sm.state == ActivityState.IDLE
    segs_after_unlock = sm.advance_to(t0 + 2015.0)
    assert sum(s.idle_seconds for s in segs_after_unlock) == pytest.approx(15.0)
