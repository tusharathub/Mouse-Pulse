"""Phase 8 verification matrix: multi-monitor layouts, long sessions, DB crash recovery, and high-volume bursts."""

from __future__ import annotations

import math
import sqlite3
import time
import tracemalloc
from datetime import date, datetime
from pathlib import Path
from queue import SimpleQueue

import pytest

from mousepulse.core.models import (
    AppIdentity,
    MonitorInfo,
    MouseEventType,
    RawMouseEvent,
)
from mousepulse.core.monitors import MonitorManager, compute_virtual_bounds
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


class _FakeMonitorProvider:
    def __init__(self, monitors: list[MonitorInfo]) -> None:
        self.monitors = list(monitors)

    def get_monitors(self) -> list[MonitorInfo]:
        return list(self.monitors)


class _FakeForegroundProvider:
    def __init__(self, app: AppIdentity) -> None:
        self.app = app

    def get_foreground_app(self) -> AppIdentity:
        return self.app


def _wait_until(predicate, timeout: float = 5.0) -> None:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if predicate():
            return
        time.sleep(0.01)
    raise AssertionError("Timed out waiting for condition")


@pytest.mark.parametrize(
    ("monitors", "p1", "p2", "expected_dist"),
    [
        # Single high-DPI monitor
        (
            [MonitorInfo(r"\\.\DISPLAY1", 2240, 1400, 0, 0, True, 150)],
            (100, 200),
            (400, 600),
            500.0,
        ),
        # Dual horizontal mixed-resolution / mixed-DPI with negative X monitor on left
        (
            [
                MonitorInfo(r"\\.\DISPLAY1", 3840, 2160, 0, 0, True, 150),
                MonitorInfo(r"\\.\DISPLAY2", 1920, 1080, -1920, 0, False, 100),
            ],
            (-100, 500),
            (100, 500),
            200.0,
        ),
        # Dual vertical arrangement with negative Y monitor above primary
        (
            [
                MonitorInfo(r"\\.\DISPLAY1", 1920, 1080, 0, 0, True, 100),
                MonitorInfo(r"\\.\DISPLAY2", 2560, 1440, -320, -1440, False, 125),
            ],
            (500, -30),
            (530, 10),
            50.0,
        ),
    ],
)
def test_multi_monitor_coordinate_matrix_and_disconnection(
    tmp_path: Path,
    monitors: list[MonitorInfo],
    p1: tuple[int, int],
    p2: tuple[int, int],
    expected_dist: float,
) -> None:
    repo = StatsRepository(DatabaseManager(tmp_path / "mousepulse.db"))
    repo.initialize()
    backend = _FakeBackend()
    mon_provider = _FakeMonitorProvider(monitors)
    mon_mgr = MonitorManager(mon_provider, repo)

    clock = _FakeClock(datetime(2026, 12, 13, 9, 0, 0).timestamp())
    day = datetime(2026, 12, 13).date()
    service = TrackingService(
        backend=backend,
        repository=repo,
        monitor_manager=mon_mgr,
        wall_clock=clock,
    )

    service.start()
    try:
        bounds = compute_virtual_bounds(service.get_monitors())
        assert bounds.monitor_count == len(monitors)

        ts = int(clock.now * 1000)
        backend.emit(RawMouseEvent(ts, MouseEventType.MOVE, p1[0], p1[1]))
        backend.emit(RawMouseEvent(ts, MouseEventType.MOVE, p2[0], p2[1]))
        _wait_until(lambda: service.get_live_daily_stats(day).movement_event_count == 2)
        assert service.get_live_daily_stats(day).total_distance_px == pytest.approx(expected_dist)

        # Simulate monitor disconnection / resolution change -> must reset anchor
        mon_provider.monitors = [monitors[0]]
        service.handle_display_change()
        backend.emit(RawMouseEvent(ts, MouseEventType.MOVE, 50, 50))
        backend.emit(RawMouseEvent(ts, MouseEventType.MOVE, 53, 54))  # 5 px
        _wait_until(lambda: service.get_live_daily_stats(day).movement_event_count == 4)
        assert service.get_live_daily_stats(day).total_distance_px == pytest.approx(expected_dist + 5.0)
    finally:
        service.stop()


def test_long_multi_hour_session_reconciles_daily_hourly_and_apps(tmp_path: Path) -> None:
    repo = StatsRepository(DatabaseManager(tmp_path / "mousepulse.db"))
    repo.initialize()
    backend = _FakeBackend()

    apps = [
        AppIdentity("VS Code", 101, "Code.exe"),
        AppIdentity("Google Chrome", 202, "chrome.exe"),
        AppIdentity("Microsoft Excel", 303, "EXCEL.EXE"),
        AppIdentity("Adobe Photoshop", 404, "Photoshop.exe"),
    ]
    fg = _FakeForegroundProvider(apps[0])
    clock = _FakeClock(datetime(2026, 12, 13, 8, 0, 0).timestamp())
    day = datetime(2026, 12, 13).date()

    service = TrackingService(
        backend=backend,
        repository=repo,
        foreground_provider=fg,
        foreground_poll_interval_seconds=60.0,
        idle_threshold_seconds=60.0,
        wall_clock=clock,
        flush_interval_seconds=60.0,
        flush_event_threshold=50,
    )

    service.start()
    try:
        # Simulate 6 hours (08:00 -> 14:00) across 4 apps with moves, clicks, pause, sleep, and lock
        for step in range(12):  # 12 x 30-min blocks
            fg.app = apps[step % len(apps)]
            service.refresh_foreground_app()

            for m in range(5):
                ts = int(clock.now * 1000)
                backend.emit(RawMouseEvent(ts, MouseEventType.MOVE, m * 10, 0))
                backend.emit(RawMouseEvent(ts, MouseEventType.MOVE, m * 10 + 3, 4))  # 5 px
                backend.emit(RawMouseEvent(ts, MouseEventType.LEFT_DOWN, m * 10 + 3, 4))
                clock.now += 10.0  # 50s active
            _wait_until(lambda expected=(step + 1) * 5: service.get_live_daily_stats(day).total_left_clicks == expected)

            # Advance remainder of 30-min block (1750s: 60s active tail + 1690s idle)
            clock.now += 1750.0
            service._processor.tick_activity(clock.now)

            if step == 3:
                # 15-minute pause excluded
                service.pause()
                clock.now += 900.0
                service.resume()
            elif step == 7:
                # 30-minute sleep excluded
                service.handle_power_suspend()
                clock.now += 1800.0
                service.handle_power_resume()
            elif step == 9:
                # 10-minute lock excluded
                service.handle_session_lock()
                clock.now += 600.0
                service.handle_session_unlock()
    finally:
        service.stop()

    daily = repo.get_daily_summary(day)
    hourly = repo.get_hourly_stats(day)
    app_usage = repo.get_application_usage(day, day)

    assert len(app_usage) == 4
    assert sum(h.distance_px for h in hourly) == pytest.approx(daily.total_distance_px)
    assert sum(h.click_count for h in hourly) == daily.total_clicks
    assert sum(h.active_time_seconds for h in hourly) == pytest.approx(daily.active_time_seconds)
    assert sum(h.idle_time_seconds for h in hourly) == pytest.approx(daily.idle_time_seconds)
    assert sum(a.foreground_duration_seconds for a in app_usage) == pytest.approx(
        daily.active_time_seconds + daily.idle_time_seconds
    )
    assert sum(a.active_mouse_duration_seconds for a in app_usage) == pytest.approx(
        daily.active_time_seconds
    )


def test_live_range_summary_never_double_counts_today(tmp_path: Path) -> None:
    repo = StatsRepository(DatabaseManager(tmp_path / "mousepulse.db"))
    repo.initialize()
    backend = _FakeBackend()
    today = date.today()
    ts = int(datetime.now().timestamp() * 1000)

    service = TrackingService(
        backend=backend,
        repository=repo,
        flush_interval_seconds=60.0,
        flush_event_threshold=100,
    )
    service.start()
    try:
        # Flush first batch to SQLite so today exists in persisted daily_stats
        backend.emit(RawMouseEvent(ts, MouseEventType.MOVE, 0, 0))
        backend.emit(RawMouseEvent(ts, MouseEventType.MOVE, 30, 40))  # 50 px
        _wait_until(lambda: service.get_live_daily_stats(today).movement_event_count == 2)
        service.flush_now()

        # Add un-flushed second batch in RAM
        backend.emit(RawMouseEvent(ts, MouseEventType.MOVE, 30, 50))  # 10 px
        _wait_until(lambda: service.get_live_daily_stats(today).movement_event_count == 3)

        live_daily = service.get_live_daily_stats(today)
        live_range = service.get_live_range_summary(today, today)
        assert len(live_range) == 1
        assert live_range[0].total_distance_px == pytest.approx(live_daily.total_distance_px)
        assert live_range[0].total_distance_px == pytest.approx(60.0)
    finally:
        service.stop()


def test_database_crash_recovery_and_transient_flush_restore(tmp_path: Path) -> None:
    db_path = tmp_path / "mousepulse.db"
    db = DatabaseManager(db_path)
    repo = StatsRepository(db)
    repo.initialize()
    backend = _FakeBackend()

    today = date.today()
    ts = int(datetime.now().timestamp() * 1000)
    service = TrackingService(
        backend=backend,
        repository=repo,
        flush_interval_seconds=60.0,
        flush_event_threshold=100,
    )

    service.start()
    try:
        backend.emit(RawMouseEvent(ts, MouseEventType.MOVE, 0, 0))
        backend.emit(RawMouseEvent(ts, MouseEventType.MOVE, 100, 0))  # 100 px
        backend.emit(RawMouseEvent(ts, MouseEventType.LEFT_DOWN, 100, 0))
        _wait_until(lambda: service.get_live_daily_stats(today).total_left_clicks == 1)

        # Simulate transient SQLite failure on flush_now -> buffer must retain data
        orig_flush = repo.flush_delta

        def failing_flush(_delta):
            raise sqlite3.OperationalError("database is locked (simulated)")

        repo.flush_delta = failing_flush  # type: ignore[method-assign]
        service.flush_now()
        assert service.get_live_daily_stats(today).total_distance_px == pytest.approx(100.0)
        assert service.get_live_daily_stats(today).total_left_clicks == 1

        # Restore working flush and persist cleanly
        repo.flush_delta = orig_flush  # type: ignore[method-assign]
        service.flush_now()
    finally:
        service.stop()

    # Re-open DB from disk with a brand-new DatabaseManager (simulating restart after crash)
    recovered_db = DatabaseManager(db_path)
    healthy, _ = recovered_db.check_health()
    assert healthy is True
    recovered_repo = StatsRepository(recovered_db)
    summary = recovered_repo.get_daily_summary(today)
    assert summary.total_distance_px == pytest.approx(100.0)
    assert summary.total_left_clicks == 1


def test_high_volume_burst_throughput_and_bounded_memory(tmp_path: Path) -> None:
    repo = StatsRepository(DatabaseManager(tmp_path / "mousepulse.db"))
    repo.initialize()
    backend = _FakeBackend()

    today = date.today()
    ts = int(datetime.now().timestamp() * 1000)
    service = TrackingService(
        backend=backend,
        repository=repo,
        flush_interval_seconds=60.0,
        flush_event_threshold=1000,
    )

    total_moves = 20_000
    tracemalloc.start()
    service.start()
    try:
        t_start = time.perf_counter()
        for i in range(total_moves):
            # Step (3, 4) -> 5.0 px per step after initial anchor at (0, 0)
            backend.emit(RawMouseEvent(ts, MouseEventType.MOVE, i * 3, i * 4))

        _wait_until(
            lambda: service.get_live_daily_stats(today).movement_event_count == total_moves,
            timeout=10.0,
        )
        elapsed = time.perf_counter() - t_start
        service.flush_now()
        current_mem, peak_mem = tracemalloc.get_traced_memory()
    finally:
        service.stop()
        tracemalloc.stop()

    summary = repo.get_daily_summary(today)
    assert summary.movement_event_count == total_moves
    assert summary.total_distance_px == pytest.approx((total_moves - 1) * 5.0)
    assert elapsed < 5.0
    # After flush, retained traced memory for pending deltas must remain small (< 10 MB)
    assert current_mem < 10 * 1024 * 1024
    assert peak_mem < 25 * 1024 * 1024
