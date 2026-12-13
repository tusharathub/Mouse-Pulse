"""Tracking coordinator connecting input collection, processing, and persistence."""

from __future__ import annotations

import logging
import threading
import time
from datetime import date
from queue import Empty, SimpleQueue

from mousepulse.core.aggregator import EventProcessor
from mousepulse.core.interfaces import MouseInputBackend, SystemEventMonitor
from mousepulse.core.models import DailyStats, MonitorInfo, RawMouseEvent, TrackingState
from mousepulse.core.monitors import (
    MonitorManager,
    VirtualDesktopBounds,
    compute_virtual_bounds,
)
from mousepulse.storage.repository import StatsRepository

logger = logging.getLogger("mousepulse.core.service")


class TrackingService:
    """Coordinates system-wide mouse capture, event processing, and batched SQLite flushes."""

    def __init__(
        self,
        backend: MouseInputBackend,
        repository: StatsRepository,
        processor: EventProcessor | None = None,
        *,
        monitor_manager: MonitorManager | None = None,
        system_event_monitor: SystemEventMonitor | None = None,
        flush_interval_seconds: float = 10.0,
        flush_event_threshold: int = 500,
    ) -> None:
        self._backend = backend
        self._repository = repository
        self._processor = processor or EventProcessor()
        self._monitor_manager = monitor_manager
        self._system_event_monitor = system_event_monitor
        self._flush_interval = max(0.5, float(flush_interval_seconds))
        self._flush_event_threshold = max(1, int(flush_event_threshold))

        self._event_queue: SimpleQueue[RawMouseEvent] = SimpleQueue()
        self._state_lock = threading.RLock()
        self._flush_lock = threading.Lock()
        self._state = TrackingState.STOPPED
        self._last_error: str | None = None

        self._stop_worker = threading.Event()
        self._worker_thread: threading.Thread | None = None
        self._last_flush_mono = time.monotonic()

    @property
    def state(self) -> TrackingState:
        with self._state_lock:
            return self._state

    @property
    def last_error(self) -> str | None:
        with self._state_lock:
            return self._last_error

    def is_backend_healthy(self) -> bool:
        return self._backend.is_healthy()

    def attach_system_event_monitor(self, monitor: SystemEventMonitor) -> None:
        """Attach an OS system event monitor after TrackingService construction."""
        with self._state_lock:
            self._system_event_monitor = monitor

    def get_monitors(self) -> list[MonitorInfo]:
        """Return currently active monitor topology."""
        if self._monitor_manager is None:
            return []
        return self._monitor_manager.get_monitors()

    def get_virtual_bounds(self) -> VirtualDesktopBounds:
        """Return virtual desktop bounding box across active monitors."""
        if self._monitor_manager is None:
            return compute_virtual_bounds([])
        return self._monitor_manager.get_virtual_bounds()

    def start(self) -> None:
        """Start tracking mouse activity (or resume if currently paused)."""
        with self._state_lock:
            if self._state == TrackingState.RUNNING:
                return
            if self._state == TrackingState.PAUSED:
                self.resume()
                return

            self._last_error = None
            self._processor.reset_anchor()
            self._clear_queue()
            self._stop_worker.clear()
            self._last_flush_mono = time.monotonic()

            if self._monitor_manager is not None:
                try:
                    self._monitor_manager.refresh()
                except Exception:
                    logger.exception("Failed to refresh monitor topology on start")

            if self._system_event_monitor is not None:
                try:
                    self._system_event_monitor.start()
                except Exception:
                    logger.exception("Failed to start system event monitor")

            try:
                self._backend.start(self._event_queue)
            except Exception as exc:
                self._last_error = str(exc)
                if self._system_event_monitor is not None:
                    self._system_event_monitor.stop()
                logger.exception("Failed to start mouse input backend")
                raise

            self._worker_thread = threading.Thread(
                target=self._worker_loop,
                name="MousePulse-Processor",
                daemon=True,
            )
            self._worker_thread.start()
            self._state = TrackingState.RUNNING
            logger.info("Tracking started")

    def pause(self) -> None:
        """Pause tracking, flush buffered stats, and reset coordinate anchor."""
        with self._state_lock:
            if self._state != TrackingState.RUNNING:
                return
            self._state = TrackingState.PAUSED

        self._backend.stop()
        self._drain_queue_into_processor()
        self._processor.reset_anchor()
        self.flush_now()
        logger.info("Tracking paused")

    def resume(self) -> None:
        """Resume tracking from a paused state with a fresh coordinate anchor."""
        with self._state_lock:
            if self._state != TrackingState.PAUSED:
                return
            self._last_error = None
            self._processor.reset_anchor()
            self._clear_queue()

            try:
                self._backend.start(self._event_queue)
            except Exception as exc:
                self._last_error = str(exc)
                logger.exception("Failed to resume mouse input backend")
                raise

            self._state = TrackingState.RUNNING
            logger.info("Tracking resumed")

    def stop(self) -> None:
        """Stop tracking, drain pending events, and flush everything safely to SQLite."""
        with self._state_lock:
            if self._state == TrackingState.STOPPED and self._worker_thread is None:
                return
            self._state = TrackingState.STOPPED
            worker = self._worker_thread
            self._worker_thread = None

        self._backend.stop()
        if self._system_event_monitor is not None:
            self._system_event_monitor.stop()
        self._stop_worker.set()
        if worker is not None:
            worker.join(timeout=3.0)

        self._drain_queue_into_processor()
        self._processor.reset_anchor()
        self.flush_now()
        logger.info("Tracking stopped")

    def reset_distance_anchor(self) -> None:
        """Reset the Euclidean distance baseline after an external discontinuity."""
        self._processor.reset_anchor()

    def handle_display_change(self) -> None:
        """Reset coordinate anchor and record updated monitor topology on display/DPI changes."""
        self._processor.reset_anchor()
        if self._monitor_manager is not None:
            try:
                monitors, changed = self._monitor_manager.refresh()
                logger.info(
                    "Display change handled (monitors=%d, topology_changed=%s)",
                    len(monitors),
                    changed,
                )
            except Exception:
                logger.exception("Failed to refresh monitor topology after display change")

    def flush_now(self) -> None:
        """Persist all buffered metric deltas atomically to SQLite."""
        with self._flush_lock:
            delta = self._processor.buffer.drain_delta()
            if delta.is_empty():
                self._last_flush_mono = time.monotonic()
                return
            try:
                self._repository.flush_delta(delta)
                self._last_flush_mono = time.monotonic()
            except Exception:
                self._processor.buffer.restore_delta(delta)
                logger.exception("Failed to flush metrics delta; restored to buffer")

    def get_live_daily_stats(self, day: date | None = None) -> DailyStats:
        """Return persisted + un-flushed metrics for ``day`` without double-counting."""
        target_day = day or date.today()
        with self._flush_lock:
            persisted = self._repository.get_daily_summary(target_day)
            pending = self._processor.buffer.snapshot_daily_pending(target_day)

        return DailyStats(
            date=target_day,
            total_distance_px=persisted.total_distance_px + pending.total_distance_px,
            total_left_clicks=persisted.total_left_clicks + pending.total_left_clicks,
            total_right_clicks=persisted.total_right_clicks + pending.total_right_clicks,
            total_middle_clicks=persisted.total_middle_clicks + pending.total_middle_clicks,
            total_scroll_events=persisted.total_scroll_events + pending.total_scroll_events,
            total_scroll_delta=persisted.total_scroll_delta + pending.total_scroll_delta,
            active_time_seconds=persisted.active_time_seconds + pending.active_time_seconds,
            idle_time_seconds=persisted.idle_time_seconds + pending.idle_time_seconds,
            movement_event_count=persisted.movement_event_count + pending.movement_event_count,
        )

    def _worker_loop(self) -> None:
        while not self._stop_worker.is_set():
            try:
                first = self._event_queue.get(timeout=0.1)
            except Empty:
                self._maybe_flush()
                continue

            if self.state == TrackingState.RUNNING:
                self._processor.process_event(first)

            processed = 1
            while processed < 2000:
                try:
                    nxt = self._event_queue.get_nowait()
                except Empty:
                    break
                if self.state == TrackingState.RUNNING:
                    self._processor.process_event(nxt)
                processed += 1

            self._maybe_flush()

    def _maybe_flush(self) -> None:
        pending = self._processor.buffer.pending_event_count
        elapsed = time.monotonic() - self._last_flush_mono
        if pending >= self._flush_event_threshold or (pending > 0 and elapsed >= self._flush_interval):
            self.flush_now()

    def _drain_queue_into_processor(self) -> None:
        while True:
            try:
                event = self._event_queue.get_nowait()
            except Empty:
                break
            self._processor.process_event(event)

    def _clear_queue(self) -> None:
        while True:
            try:
                self._event_queue.get_nowait()
            except Empty:
                break
