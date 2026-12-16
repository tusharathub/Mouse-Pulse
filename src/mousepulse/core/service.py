"""Tracking coordinator connecting input collection, processing, and persistence."""

from __future__ import annotations

import logging
import threading
import time
from collections.abc import Callable
from datetime import date, datetime
from queue import Empty, SimpleQueue
from typing import TYPE_CHECKING

from mousepulse.core.activity import ActivityStateMachine
from mousepulse.core.aggregator import EventProcessor
from mousepulse.core.interfaces import (
    ForegroundAppProvider,
    MouseInputBackend,
    SystemEventMonitor,
)
from mousepulse.core.models import (
    ActivityState,
    AppIdentity,
    AppUsageStats,
    DailyStats,
    HourlyStats,
    MonitorInfo,
    MouseEventType,
    RawMouseEvent,
    TrackingState,
)
from mousepulse.core.monitors import (
    MonitorManager,
    VirtualDesktopBounds,
    compute_virtual_bounds,
)

if TYPE_CHECKING:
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
        foreground_provider: ForegroundAppProvider | None = None,
        foreground_poll_interval_seconds: float = 0.25,
        idle_threshold_seconds: float = 60.0,
        wall_clock: Callable[[], float] | None = None,
        flush_interval_seconds: float = 10.0,
        flush_event_threshold: int = 500,
    ) -> None:
        self._backend = backend
        self._repository = repository
        if processor is not None:
            self._processor = processor
        else:
            self._processor = EventProcessor(
                activity_machine=ActivityStateMachine(idle_threshold_seconds=idle_threshold_seconds)
            )
        self._monitor_manager = monitor_manager
        self._system_event_monitor = system_event_monitor
        self._foreground_provider = foreground_provider
        self._foreground_poll_interval = max(0.05, float(foreground_poll_interval_seconds))
        self._wall_clock = wall_clock or time.time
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
        self._last_fg_poll_mono = 0.0

    @property
    def state(self) -> TrackingState:
        with self._state_lock:
            return self._state

    @property
    def activity_state(self) -> ActivityState:
        return self._processor.activity_state

    def set_idle_threshold(self, seconds: float) -> None:
        """Update the idle detection threshold in seconds."""
        self._processor.set_idle_threshold(seconds)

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

    def get_current_foreground_app(self) -> AppIdentity | None:
        """Return the currently attributed foreground application, if available."""
        return self._processor.current_app

    def refresh_foreground_app(self) -> AppIdentity | None:
        """Poll the foreground provider and switch app attribution cleanly if changed."""
        app = self._sample_foreground_app()
        if app is not None:
            self._processor.set_foreground_app(app, self._wall_clock())
        self._last_fg_poll_mono = time.monotonic()
        return app

    def _sample_foreground_app(self) -> AppIdentity | None:
        if self._foreground_provider is None:
            return None
        try:
            return self._foreground_provider.get_foreground_app()
        except Exception:
            logger.exception("Failed to resolve foreground application")
            return None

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

            self._processor.start_activity(self._wall_clock(), app=self._sample_foreground_app())
            self._last_fg_poll_mono = time.monotonic()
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
        self._processor.pause_activity(self._wall_clock())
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

            self._processor.start_activity(self._wall_clock(), app=self._sample_foreground_app())
            self._last_fg_poll_mono = time.monotonic()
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
        self._processor.pause_activity(self._wall_clock())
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

    def handle_power_suspend(self) -> None:
        """Suspend activity accounting, reset anchor, and flush before system sleep."""
        self._processor.suspend_activity(self._wall_clock(), reason="sleep")
        self._processor.reset_anchor()
        self.flush_now()
        logger.info("System power suspend handled")

    def handle_power_resume(self) -> None:
        """Resume activity accounting after sleep and recover the input hook if needed."""
        self._processor.reset_anchor()
        self._clear_queue()
        self._processor.resume_activity(
            self._wall_clock(),
            reason="sleep",
            app=self._sample_foreground_app(),
        )
        self._ensure_backend_running_if_active()
        logger.info("System power resume handled")

    def handle_session_lock(self) -> None:
        """Suspend activity accounting and flush when workstation is locked."""
        self._processor.suspend_activity(self._wall_clock(), reason="lock")
        self._processor.reset_anchor()
        self.flush_now()
        logger.info("Workstation lock handled")

    def handle_session_unlock(self) -> None:
        """Resume activity accounting with a fresh coordinate anchor after unlock."""
        self._processor.reset_anchor()
        self._clear_queue()
        self._processor.resume_activity(
            self._wall_clock(),
            reason="lock",
            app=self._sample_foreground_app(),
        )
        self._ensure_backend_running_if_active()
        logger.info("Workstation unlock handled")

    def _ensure_backend_running_if_active(self) -> None:
        if self.state == TrackingState.RUNNING and not self._backend.is_healthy():
            try:
                self._backend.stop()
                self._backend.start(self._event_queue)
            except Exception as exc:
                self._last_error = str(exc)
                logger.exception("Failed to restart mouse backend after system resume")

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

    def get_live_range_summary(
        self,
        start_date: date,
        end_date: date,
    ) -> list[DailyStats]:
        """Return persisted + un-flushed daily summaries across ``[start_date, end_date]``."""
        with self._flush_lock:
            persisted = {r.date: r for r in self._repository.get_range_summary(start_date, end_date)}
            candidate_days = set(persisted.keys()) | {date.today()}
            for day_key in candidate_days:
                if start_date <= day_key <= end_date:
                    pending = self._processor.buffer.snapshot_daily_pending(day_key)
                    if (
                        pending.total_distance_px > 0
                        or pending.total_clicks > 0
                        or pending.total_scroll_events > 0
                        or pending.active_time_seconds > 0
                        or pending.idle_time_seconds > 0
                        or pending.movement_event_count > 0
                    ):
                        base = persisted.get(day_key, DailyStats(date=day_key))
                        persisted[day_key] = DailyStats(
                            date=day_key,
                            total_distance_px=base.total_distance_px + pending.total_distance_px,
                            total_left_clicks=base.total_left_clicks + pending.total_left_clicks,
                            total_right_clicks=base.total_right_clicks + pending.total_right_clicks,
                            total_middle_clicks=base.total_middle_clicks + pending.total_middle_clicks,
                            total_scroll_events=base.total_scroll_events + pending.total_scroll_events,
                            total_scroll_delta=base.total_scroll_delta + pending.total_scroll_delta,
                            active_time_seconds=base.active_time_seconds + pending.active_time_seconds,
                            idle_time_seconds=base.idle_time_seconds + pending.idle_time_seconds,
                            movement_event_count=base.movement_event_count + pending.movement_event_count,
                        )
        return [persisted[d] for d in sorted(persisted.keys())]

    def clear_all_data(self) -> None:
        """Clear both buffered in-memory deltas and all persisted SQLite records."""
        with self._flush_lock:
            self._processor.buffer.drain_delta()
            self._processor.reset_anchor()
            if self.state == TrackingState.RUNNING:
                self._processor.start_activity(self._wall_clock(), app=self._sample_foreground_app())
            self._repository.clear_all_data()
            self._last_flush_mono = time.monotonic()
        logger.info("Cleared all buffered and persisted activity data")

    def get_live_hourly_stats(self, day: date | None = None) -> list[HourlyStats]:
        """Return persisted + un-flushed hourly stats for ``day`` ordered by hour."""
        target_day = day or date.today()
        with self._flush_lock:
            persisted = {h.hour: h for h in self._repository.get_hourly_stats(target_day)}
            pending = self._processor.buffer.snapshot_hourly_pending(target_day)

        hours = sorted(set(persisted.keys()) | set(pending.keys()))
        merged: list[HourlyStats] = []
        for hr in hours:
            p = persisted.get(hr)
            q = pending.get(hr)
            merged.append(
                HourlyStats(
                    date=target_day,
                    hour=hr,
                    distance_px=(p.distance_px if p else 0.0) + (q.distance_px if q else 0.0),
                    click_count=(p.click_count if p else 0) + (q.click_count if q else 0),
                    scroll_events=(p.scroll_events if p else 0) + (q.scroll_events if q else 0),
                    active_time_seconds=(p.active_time_seconds if p else 0.0)
                    + (q.active_time_seconds if q else 0.0),
                    idle_time_seconds=(p.idle_time_seconds if p else 0.0)
                    + (q.idle_time_seconds if q else 0.0),
                )
            )
        return merged

    def get_live_application_usage(
        self,
        start_date: date | None = None,
        end_date: date | None = None,
    ) -> list[AppUsageStats]:
        """Return persisted + un-flushed per-application stats sorted by foreground duration."""
        s = start_date or date.today()
        e = end_date or s
        with self._flush_lock:
            persisted = self._repository.get_application_usage(s, e)
            pending = self._processor.buffer.snapshot_app_usage_pending(s, e)

        by_app: dict[str, AppUsageStats] = {row.application_name: row for row in persisted}
        for app_name, p in pending.items():
            existing = by_app.get(app_name)
            if existing is None:
                by_app[app_name] = p
            else:
                by_app[app_name] = AppUsageStats(
                    date=e,
                    application_name=app_name,
                    process_identifier=max(existing.process_identifier, p.process_identifier),
                    executable_name=p.executable_name or existing.executable_name,
                    foreground_duration_seconds=(
                        existing.foreground_duration_seconds + p.foreground_duration_seconds
                    ),
                    active_mouse_duration_seconds=(
                        existing.active_mouse_duration_seconds + p.active_mouse_duration_seconds
                    ),
                    distance_px=existing.distance_px + p.distance_px,
                    click_count=existing.click_count + p.click_count,
                )

        return sorted(
            by_app.values(),
            key=lambda row: row.foreground_duration_seconds,
            reverse=True,
        )

    def _process_single_event(self, event: RawMouseEvent) -> None:
        app: AppIdentity | None = None
        if event.event_type in (
            MouseEventType.LEFT_DOWN,
            MouseEventType.RIGHT_DOWN,
            MouseEventType.MIDDLE_DOWN,
        ):
            app = self._sample_foreground_app()
            self._last_fg_poll_mono = time.monotonic()
        self._processor.process_event(event, app=app)

    def _maybe_poll_foreground(self) -> None:
        if self._foreground_provider is None:
            return
        if time.monotonic() - self._last_fg_poll_mono >= self._foreground_poll_interval:
            self.refresh_foreground_app()

    def _worker_loop(self) -> None:
        while not self._stop_worker.is_set():
            try:
                first = self._event_queue.get(timeout=0.1)
            except Empty:
                if self.state == TrackingState.RUNNING:
                    self._maybe_poll_foreground()
                    self._processor.tick_activity(self._wall_clock())
                self._maybe_flush()
                continue

            if self.state == TrackingState.RUNNING:
                self._maybe_poll_foreground()
                self._process_single_event(first)

            processed = 1
            while processed < 2000:
                try:
                    nxt = self._event_queue.get_nowait()
                except Empty:
                    break
                if self.state == TrackingState.RUNNING:
                    self._process_single_event(nxt)
                processed += 1

            if self.state == TrackingState.RUNNING:
                self._processor.tick_activity(self._wall_clock())
            self._maybe_flush()

    def _maybe_flush(self) -> None:
        pending = self._processor.buffer.pending_event_count
        has_data = self._processor.buffer.has_pending_data()
        elapsed = time.monotonic() - self._last_flush_mono
        if pending >= self._flush_event_threshold or (has_data and elapsed >= self._flush_interval):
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
