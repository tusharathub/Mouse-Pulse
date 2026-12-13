"""Integration tests for Phase 4 activity/idle accounting, sleep/wake, and lock/unlock."""

from __future__ import annotations

import time
from datetime import datetime
from pathlib import Path
from queue import SimpleQueue

import pytest

from mousepulse.core.models import ActivityState, MouseEventType, RawMouseEvent, TrackingState
from mousepulse.core.service import TrackingService
from mousepulse.storage.database import DatabaseManager
from mousepulse.storage.repository import StatsRepository


class _FakeClock:
    def __init__(self, initial_ts: float) -> None:
        self.now = initial_ts

    def __call__(self) -> float:
        return self.now


class _FakeBackend:
    def __init__(self) -> None:
        self.queue: SimpleQueue[RawMouseEvent] | None = None
        self.running = False

    def start(self, event_queue: SimpleQueue[RawMouseEvent]) -> None:
        self.queue = event_queue
        self.running = True

    def stop(self) -> None:
        self.running = False

    def is_healthy(self) -> bool:
        return self.running

    def emit(self, event: RawMouseEvent) -> None:
        if self.queue is not None:
            self.queue.put_nowait(event)


def _wait_until(predicate, timeout: float = 2.0) -> None:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if predicate():
            return
        time.sleep(0.01)
    raise AssertionError("Timed out waiting for condition")


def test_tracking_service_reconciles_daily_and_hourly_across_midnight_sleep_and_lock(
    tmp_path: Path,
) -> None:
    repo = StatsRepository(DatabaseManager(tmp_path / "mousepulse.db"))
    repo.initialize()
    backend = _FakeBackend()

    day1_dt = datetime(2026, 12, 12, 23, 59, 0)
    day1 = day1_dt.date()
    day2 = datetime(2026, 12, 13, 0, 0, 0).date()
    clock = _FakeClock(day1_dt.timestamp())

    service = TrackingService(
        backend=backend,
        repository=repo,
        idle_threshold_seconds=60.0,
        wall_clock=clock,
        flush_interval_seconds=60.0,
        flush_event_threshold=100,
    )

    service.start()
    try:
        # Move at 23:59:00 and 23:59:00 -> 100px, enters ACTIVE.
        backend.emit(RawMouseEvent(int(clock.now * 1000), MouseEventType.MOVE, 0, 0))
        backend.emit(RawMouseEvent(int(clock.now * 1000), MouseEventType.MOVE, 60, 80))
        _wait_until(lambda: service.get_live_daily_stats(day1).movement_event_count == 2)

        # Advance clock across midnight to 00:01:30 (150s total since 23:59:00):
        # 60s ACTIVE in 23:59..00:00 (Day 1 hour 23) + 90s IDLE in 00:00..00:01:30 (Day 2 hour 0).
        clock.now += 150.0
        _wait_until(lambda: service.activity_state == ActivityState.IDLE)

        # Sleep for 1 hour: excluded from active/idle time and resets coordinate anchor.
        service.handle_power_suspend()
        assert service.activity_state == ActivityState.SUSPENDED
        clock.now += 3600.0
        service.handle_power_resume()
        assert service.activity_state == ActivityState.IDLE

        # Lock for 30 minutes: also excluded.
        service.handle_session_lock()
        assert service.activity_state == ActivityState.SUSPENDED
        clock.now += 1800.0
        service.handle_session_unlock()
        assert service.activity_state == ActivityState.IDLE

        # Next movement at far coordinates (2000, 1000) -> (2003, 1004) must only add 5px.
        backend.emit(RawMouseEvent(int(clock.now * 1000), MouseEventType.MOVE, 2000, 1000))
        backend.emit(RawMouseEvent(int(clock.now * 1000), MouseEventType.MOVE, 2003, 1004))
        _wait_until(lambda: service.get_live_daily_stats(day2).movement_event_count == 2)
    finally:
        service.stop()

    assert service.state == TrackingState.STOPPED

    d1_daily = repo.get_daily_summary(day1)
    d1_hourly = repo.get_hourly_stats(day1)
    assert d1_daily.total_distance_px == pytest.approx(100.0)
    assert d1_daily.active_time_seconds == pytest.approx(60.0)
    assert d1_daily.idle_time_seconds == pytest.approx(0.0)
    assert sum(h.active_time_seconds for h in d1_hourly) == pytest.approx(d1_daily.active_time_seconds)
    assert sum(h.idle_time_seconds for h in d1_hourly) == pytest.approx(d1_daily.idle_time_seconds)

    d2_daily = repo.get_daily_summary(day2)
    d2_hourly = repo.get_hourly_stats(day2)
    assert d2_daily.total_distance_px == pytest.approx(5.0)
    assert d2_daily.active_time_seconds == pytest.approx(0.0)
    assert d2_daily.idle_time_seconds == pytest.approx(90.0)
    assert sum(h.active_time_seconds for h in d2_hourly) == pytest.approx(d2_daily.active_time_seconds)
    assert sum(h.idle_time_seconds for h in d2_hourly) == pytest.approx(d2_daily.idle_time_seconds)


def test_unlock_while_paused_keeps_tracking_paused(tmp_path: Path) -> None:
    repo = StatsRepository(DatabaseManager(tmp_path / "mousepulse.db"))
    repo.initialize()
    backend = _FakeBackend()
    clock = _FakeClock(datetime(2026, 12, 13, 12, 0, 0).timestamp())

    service = TrackingService(backend=backend, repository=repo, wall_clock=clock)
    service.start()
    try:
        service.pause()
        service.handle_session_lock()
        clock.now += 600.0
        service.handle_session_unlock()
        assert service.state == TrackingState.PAUSED
        assert service.activity_state == ActivityState.PAUSED
        assert backend.is_healthy() is False
    finally:
        service.stop()
