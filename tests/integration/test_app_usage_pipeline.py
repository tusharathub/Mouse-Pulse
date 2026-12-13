"""Integration tests for Phase 5 application usage tracking and Win32 smoke check."""

from __future__ import annotations

import sys
import time
from datetime import datetime
from pathlib import Path
from queue import SimpleQueue

import pytest

from mousepulse.core.foreground import NO_FOREGROUND_APP
from mousepulse.core.models import AppIdentity, MouseEventType, RawMouseEvent
from mousepulse.core.service import TrackingService
from mousepulse.storage.database import DatabaseManager
from mousepulse.storage.repository import StatsRepository
from mousepulse.win32.foreground import Win32ForegroundAppProvider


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


class _FakeForegroundProvider:
    def __init__(self, initial: AppIdentity) -> None:
        self.current = initial

    def get_foreground_app(self) -> AppIdentity:
        return self.current


def _wait_until(predicate, timeout: float = 2.0) -> None:
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if predicate():
            return
        time.sleep(0.01)
    raise AssertionError("Timed out waiting for condition")


def test_tracking_service_attributes_app_switching_clicks_and_persists(tmp_path: Path) -> None:
    repo = StatsRepository(DatabaseManager(tmp_path / "mousepulse.db"))
    repo.initialize()
    backend = _FakeBackend()

    vscode = AppIdentity("VS Code", 1111, "Code.exe")
    chrome = AppIdentity("Google Chrome", 2222, "chrome.exe")
    desktop = AppIdentity("Windows Desktop", 3333, "explorer.exe")
    fg_provider = _FakeForegroundProvider(vscode)

    t0 = datetime(2026, 12, 13, 15, 0, 0).timestamp()
    day = datetime(2026, 12, 13).date()
    clock = _FakeClock(t0)

    service = TrackingService(
        backend=backend,
        repository=repo,
        foreground_provider=fg_provider,
        foreground_poll_interval_seconds=60.0,
        idle_threshold_seconds=60.0,
        wall_clock=clock,
        flush_interval_seconds=60.0,
        flush_event_threshold=100,
    )

    service.start()
    try:
        # 30s in VS Code with movement
        backend.emit(RawMouseEvent(int(clock.now * 1000), MouseEventType.MOVE, 0, 0))
        backend.emit(RawMouseEvent(int(clock.now * 1000), MouseEventType.MOVE, 30, 40))  # 50 px
        _wait_until(lambda: service.get_live_daily_stats(day).movement_event_count == 2)

        clock.now += 30.0
        fg_provider.current = chrome
        service.refresh_foreground_app()

        # Click in Chrome immediately switches/credits Chrome
        backend.emit(RawMouseEvent(int(clock.now * 1000), MouseEventType.LEFT_DOWN, 30, 40))
        backend.emit(RawMouseEvent(int(clock.now * 1000), MouseEventType.RIGHT_DOWN, 30, 40))
        _wait_until(lambda: service.get_live_daily_stats(day).total_clicks == 2)

        # Advance 90s in Chrome (60s active + 30s idle)
        clock.now += 90.0
        fg_provider.current = desktop
        service.refresh_foreground_app()

        # Minimized / transition state (NO_FOREGROUND_APP) for 15s
        clock.now += 15.0
        fg_provider.current = NO_FOREGROUND_APP
        service.refresh_foreground_app()
        clock.now += 15.0
    finally:
        service.stop()

    usage = repo.get_application_usage(day, day)
    by_name = {u.application_name: u for u in usage}

    assert by_name["Google Chrome"].foreground_duration_seconds == pytest.approx(90.0)
    assert by_name["Google Chrome"].active_mouse_duration_seconds == pytest.approx(60.0)
    assert by_name["Google Chrome"].click_count == 2

    assert by_name["VS Code"].foreground_duration_seconds == pytest.approx(30.0)
    assert by_name["VS Code"].active_mouse_duration_seconds == pytest.approx(30.0)
    assert by_name["VS Code"].distance_px == pytest.approx(50.0)

    assert by_name["Windows Desktop"].foreground_duration_seconds == pytest.approx(15.0)
    assert by_name[NO_FOREGROUND_APP.application_name].foreground_duration_seconds == pytest.approx(15.0)

    daily = repo.get_daily_summary(day)
    assert sum(u.foreground_duration_seconds for u in usage) == pytest.approx(
        daily.active_time_seconds + daily.idle_time_seconds
    )
    assert sum(u.active_mouse_duration_seconds for u in usage) == pytest.approx(
        daily.active_time_seconds
    )


@pytest.mark.skipif(sys.platform != "win32", reason="Windows-only foreground provider smoke test")
def test_win32_foreground_app_provider_returns_valid_identity() -> None:
    provider = Win32ForegroundAppProvider()
    identity = provider.get_foreground_app()
    assert isinstance(identity, AppIdentity)
    assert identity.application_name
