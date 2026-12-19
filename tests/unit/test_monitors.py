"""Unit tests for multi-monitor bounds, topology detection, and display-change resets."""

from __future__ import annotations

import time
from datetime import datetime
from pathlib import Path
from queue import SimpleQueue

import pytest

from mousepulse.core.models import MonitorInfo, MouseEventType, RawMouseEvent
from mousepulse.core.monitors import (
    MonitorManager,
    compute_virtual_bounds,
    topology_signature,
)
from mousepulse.core.service import TrackingService
from mousepulse.storage.database import DatabaseManager
from mousepulse.storage.repository import StatsRepository


class FakeMonitorProvider:
    def __init__(self, monitors: list[MonitorInfo]) -> None:
        self.monitors = list(monitors)

    def get_monitors(self) -> list[MonitorInfo]:
        return list(self.monitors)


class _DummyBackend:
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


def test_compute_virtual_bounds_with_negative_and_mixed_layouts() -> None:
    empty = compute_virtual_bounds([])
    assert empty.monitor_count == 0
    assert empty.width == 0
    assert empty.height == 0

    # Left vertical monitor at (-1080, -400) + Primary 4K at (0, 0)
    monitors = [
        MonitorInfo(r"\\.\DISPLAY1", 3840, 2160, 0, 0, True, 150),
        MonitorInfo(r"\\.\DISPLAY2", 1080, 1920, -1080, -400, False, 100),
    ]
    bounds = compute_virtual_bounds(monitors)
    assert bounds.monitor_count == 2
    assert bounds.left == -1080
    assert bounds.top == -400
    assert bounds.right == 3840
    assert bounds.bottom == 2160
    assert bounds.width == 4920
    assert bounds.height == 2560


def test_topology_signature_detects_changes_independent_of_order() -> None:
    m1 = MonitorInfo(r"\\.\DISPLAY1", 1920, 1080, 0, 0, True, 100)
    m2 = MonitorInfo(r"\\.\DISPLAY2", 2560, 1440, 1920, 0, False, 125)
    assert topology_signature([m1, m2]) == topology_signature([m2, m1])

    m2_scaled = MonitorInfo(r"\\.\DISPLAY2", 2560, 1440, 1920, 0, False, 150)
    assert topology_signature([m1, m2]) != topology_signature([m1, m2_scaled])


def test_monitor_manager_records_only_on_new_or_changed_topology(tmp_path: Path) -> None:
    db = DatabaseManager(tmp_path / "mousepulse.db")
    repo = StatsRepository(db)
    repo.initialize()

    m1 = MonitorInfo(r"\\.\DISPLAY1", 2240, 1400, 0, 0, True, 150)
    m2 = MonitorInfo(r"\\.\DISPLAY2", 1920, 1080, -1920, 0, False, 100)
    provider = FakeMonitorProvider([m1])

    mgr = MonitorManager(provider, repo)
    monitors, changed = mgr.refresh()
    assert len(monitors) == 1
    assert changed is False

    # Same topology on subsequent refresh or fresh MonitorManager instance must not duplicate rows.
    _, changed_again = mgr.refresh()
    assert changed_again is False

    mgr_restarted = MonitorManager(provider, repo)
    mgr_restarted.refresh()
    with db.connection() as conn:
        count = conn.execute("SELECT COUNT(*) FROM monitor_configurations;").fetchone()[0]
    assert count == 1

    # Connecting second monitor triggers topology change and persists snapshot.
    provider.monitors = [m1, m2]
    monitors2, changed2 = mgr_restarted.refresh()
    assert len(monitors2) == 2
    assert changed2 is True
    assert len(repo.get_latest_monitor_configurations()) == 2


def test_display_change_resets_distance_anchor_and_updates_topology(tmp_path: Path) -> None:
    repo = StatsRepository(DatabaseManager(tmp_path / "mousepulse.db"))
    repo.initialize()

    m1 = MonitorInfo(r"\\.\DISPLAY1", 2240, 1400, 0, 0, True, 150)
    m2 = MonitorInfo(r"\\.\DISPLAY2", 1920, 1080, -1920, 0, False, 100)
    provider = FakeMonitorProvider([m1])
    mgr = MonitorManager(provider, repo)
    backend = _DummyBackend()

    service = TrackingService(
        backend=backend,
        repository=repo,
        monitor_manager=mgr,
        flush_interval_seconds=60.0,
        flush_event_threshold=100,
    )
    today = datetime.now().date()
    ts = int(datetime.now().timestamp() * 1000)

    service.start()
    try:
        backend.emit(RawMouseEvent(ts, MouseEventType.MOVE, 100, 100))
        backend.emit(RawMouseEvent(ts, MouseEventType.MOVE, 130, 140))  # 50 px
        deadline = time.monotonic() + 2.0
        while time.monotonic() < deadline and service.get_live_daily_stats(today).movement_event_count < 2:
            time.sleep(0.01)

        # Simulate monitor disconnect / resolution change.
        provider.monitors = [m1, m2]
        service.handle_display_change()
        assert len(service.get_monitors()) == 2

        # Next coordinate on negative-coordinate monitor must establish a new anchor (0 px jump).
        backend.emit(RawMouseEvent(ts, MouseEventType.MOVE, -1500, 500))
        backend.emit(RawMouseEvent(ts, MouseEventType.MOVE, -1500, 525))  # 25 px
        deadline = time.monotonic() + 2.0
        while time.monotonic() < deadline and service.get_live_daily_stats(today).movement_event_count < 4:
            time.sleep(0.01)

        assert service.get_live_daily_stats(today).total_distance_px == pytest.approx(75.0)
    finally:
        service.stop()
