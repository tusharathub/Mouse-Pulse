"""Integration tests for the Phase 2 tracking pipeline and Win32 hook smoke check."""

from __future__ import annotations

import sys
import time
from datetime import datetime
from pathlib import Path
from queue import SimpleQueue

import pytest

from mousepulse.core.models import MouseEventType, RawMouseEvent, TrackingState
from mousepulse.core.service import TrackingService
from mousepulse.storage.database import DatabaseManager
from mousepulse.storage.repository import StatsRepository
from mousepulse.win32.mouse_hook import LowLevelMouseHookBackend


class FakeMouseBackend:
    """Deterministic in-memory MouseInputBackend for pipeline tests."""

    def __init__(self) -> None:
        self.queue: SimpleQueue[RawMouseEvent] | None = None
        self.healthy = False
        self.start_calls = 0
        self.stop_calls = 0

    def start(self, event_queue: SimpleQueue[RawMouseEvent]) -> None:
        self.queue = event_queue
        self.healthy = True
        self.start_calls += 1

    def stop(self) -> None:
        self.healthy = False
        self.stop_calls += 1

    def is_healthy(self) -> bool:
        return self.healthy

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


def test_tracking_service_live_stats_pause_resume_and_flush(tmp_path: Path) -> None:
    repo = StatsRepository(DatabaseManager(tmp_path / "mousepulse.db"))
    repo.initialize()
    backend = FakeMouseBackend()
    service = TrackingService(
        backend=backend,
        repository=repo,
        flush_interval_seconds=60.0,
        flush_event_threshold=100,
    )

    today = datetime.now().date()
    ts = int(datetime.now().timestamp() * 1000)

    service.start()
    assert service.state == TrackingState.RUNNING
    assert service.is_backend_healthy() is True

    backend.emit(RawMouseEvent(ts, MouseEventType.MOVE, 0, 0))
    backend.emit(RawMouseEvent(ts, MouseEventType.MOVE, 60, 80))  # 100 px
    backend.emit(RawMouseEvent(ts, MouseEventType.LEFT_DOWN, 60, 80))
    backend.emit(RawMouseEvent(ts, MouseEventType.WHEEL_V, 60, 80, wheel_delta=-120))

    _wait_until(lambda: service.get_live_daily_stats(today).movement_event_count == 2)
    live = service.get_live_daily_stats(today)
    assert live.total_distance_px == pytest.approx(100.0)
    assert live.total_left_clicks == 1
    assert live.total_scroll_events == 1
    assert live.total_scroll_delta == 120

    # Pausing stops backend, resets anchor, and flushes pending metrics to SQLite.
    service.pause()
    assert service.state == TrackingState.PAUSED
    assert backend.stop_calls == 1
    persisted = repo.get_daily_summary(today)
    assert persisted.total_distance_px == pytest.approx(100.0)

    # Resuming at a completely different coordinate must NOT add an artificial jump.
    service.resume()
    assert service.state == TrackingState.RUNNING
    backend.emit(RawMouseEvent(ts, MouseEventType.MOVE, 2000, 1200))
    backend.emit(RawMouseEvent(ts, MouseEventType.MOVE, 2003, 1204))  # 5 px

    _wait_until(lambda: service.get_live_daily_stats(today).movement_event_count == 4)
    service.stop()
    assert service.state == TrackingState.STOPPED

    final = repo.get_daily_summary(today)
    assert final.total_distance_px == pytest.approx(105.0)
    assert final.total_left_clicks == 1
    assert final.total_scroll_events == 1


def test_tracking_service_auto_flushes_at_event_threshold(tmp_path: Path) -> None:
    repo = StatsRepository(DatabaseManager(tmp_path / "mousepulse.db"))
    repo.initialize()
    backend = FakeMouseBackend()
    service = TrackingService(
        backend=backend,
        repository=repo,
        flush_interval_seconds=60.0,
        flush_event_threshold=5,
    )

    today = datetime.now().date()
    ts = int(datetime.now().timestamp() * 1000)
    service.start()
    try:
        for i in range(6):
            backend.emit(RawMouseEvent(ts, MouseEventType.MOVE, i * 10, 0))
        _wait_until(lambda: repo.get_daily_summary(today).movement_event_count >= 5)
        assert repo.get_daily_summary(today).total_distance_px >= 40.0
    finally:
        service.stop()


@pytest.mark.skipif(sys.platform != "win32", reason="Windows-only WH_MOUSE_LL smoke test")
def test_win32_low_level_mouse_hook_starts_and_stops_cleanly() -> None:
    backend = LowLevelMouseHookBackend()
    queue: SimpleQueue[RawMouseEvent] = SimpleQueue()
    backend.start(queue)
    try:
        assert backend.is_healthy() is True
    finally:
        backend.stop()
    assert backend.is_healthy() is False
