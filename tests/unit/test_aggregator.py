"""Unit tests for EventProcessor and PendingMetricsBuffer."""

from __future__ import annotations

from datetime import datetime

import pytest

from mousepulse.core.aggregator import EventProcessor
from mousepulse.core.models import MouseEventType, RawMouseEvent


def _ts(year: int, month: int, day: int, hour: int, minute: int) -> int:
    return int(datetime(year, month, day, hour, minute).timestamp() * 1000)


def test_processor_aggregates_moves_clicks_and_scrolls() -> None:
    proc = EventProcessor()
    t1 = _ts(2026, 12, 12, 10, 15)

    assert proc.process_event(RawMouseEvent(t1, MouseEventType.MOVE, 0, 0)) == 0.0
    assert proc.process_event(RawMouseEvent(t1, MouseEventType.MOVE, 30, 40)) == pytest.approx(50.0)
    proc.process_event(RawMouseEvent(t1, MouseEventType.LEFT_DOWN, 30, 40))
    proc.process_event(RawMouseEvent(t1, MouseEventType.RIGHT_DOWN, 30, 40))
    proc.process_event(RawMouseEvent(t1, MouseEventType.MIDDLE_DOWN, 30, 40))
    proc.process_event(RawMouseEvent(t1, MouseEventType.WHEEL_V, 30, 40, wheel_delta=120))
    proc.process_event(RawMouseEvent(t1, MouseEventType.WHEEL_V, 30, 40, wheel_delta=-120))
    proc.process_event(RawMouseEvent(t1, MouseEventType.WHEEL_H, 30, 40, wheel_delta=60))

    day = datetime(2026, 12, 12).date()
    snap = proc.buffer.snapshot_daily_pending(day)
    assert snap.total_distance_px == pytest.approx(50.0)
    assert snap.movement_event_count == 2
    assert snap.total_left_clicks == 1
    assert snap.total_right_clicks == 1
    assert snap.total_middle_clicks == 1
    assert snap.total_clicks == 3
    assert snap.total_scroll_events == 3
    assert snap.total_scroll_delta == 300
    assert proc.buffer.pending_event_count == 8


def test_processor_ignore_injected_flag() -> None:
    proc = EventProcessor(ignore_injected=True)
    t1 = _ts(2026, 12, 12, 10, 15)

    proc.process_event(RawMouseEvent(t1, MouseEventType.MOVE, 0, 0, injected=False))
    dist = proc.process_event(RawMouseEvent(t1, MouseEventType.MOVE, 500, 500, injected=True))
    assert dist == 0.0
    assert proc.buffer.pending_event_count == 1


def test_drain_and_restore_delta_on_flush_failure_and_midnight_split() -> None:
    proc = EventProcessor()
    t_late = _ts(2026, 12, 12, 23, 59)
    t_early = _ts(2026, 12, 13, 0, 1)

    proc.process_event(RawMouseEvent(t_late, MouseEventType.MOVE, 0, 0))
    proc.process_event(RawMouseEvent(t_late, MouseEventType.MOVE, 10, 0))
    proc.process_event(RawMouseEvent(t_early, MouseEventType.LEFT_DOWN, 10, 0))

    drained = proc.buffer.drain_delta()
    assert proc.buffer.pending_event_count == 0
    assert len(drained.daily) == 2
    assert (datetime(2026, 12, 12).date(), 23) in drained.hourly
    assert (datetime(2026, 12, 13).date(), 0) in drained.hourly

    proc.buffer.restore_delta(drained)
    assert proc.buffer.pending_event_count == 3
    assert proc.buffer.snapshot_daily_pending(datetime(2026, 12, 12).date()).total_distance_px == pytest.approx(10.0)
    assert proc.buffer.snapshot_daily_pending(datetime(2026, 12, 13).date()).total_left_clicks == 1
