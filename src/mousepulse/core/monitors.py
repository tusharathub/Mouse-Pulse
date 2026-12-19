"""Multi-monitor geometry helpers and topology change tracking."""

from __future__ import annotations

import logging
import threading
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import TYPE_CHECKING

from mousepulse.core.interfaces import MonitorProvider
from mousepulse.core.models import MonitorInfo

if TYPE_CHECKING:
    from mousepulse.storage.repository import StatsRepository

logger = logging.getLogger("mousepulse.core.monitors")


@dataclass(frozen=True)
class VirtualDesktopBounds:
    """Bounding box spanning all connected monitors in virtual-desktop coordinates."""

    left: int
    top: int
    right: int
    bottom: int
    width: int
    height: int
    monitor_count: int


def compute_virtual_bounds(monitors: list[MonitorInfo]) -> VirtualDesktopBounds:
    """Compute the virtual desktop bounding rectangle across all monitors.

    Supports negative monitor coordinates (monitors positioned left of or above primary).
    """
    if not monitors:
        return VirtualDesktopBounds(
            left=0,
            top=0,
            right=0,
            bottom=0,
            width=0,
            height=0,
            monitor_count=0,
        )

    left = min(m.monitor_position_x for m in monitors)
    top = min(m.monitor_position_y for m in monitors)
    right = max(m.monitor_position_x + m.resolution_width for m in monitors)
    bottom = max(m.monitor_position_y + m.resolution_height for m in monitors)
    return VirtualDesktopBounds(
        left=left,
        top=top,
        right=right,
        bottom=bottom,
        width=max(0, right - left),
        height=max(0, bottom - top),
        monitor_count=len(monitors),
    )


def topology_signature(monitors: list[MonitorInfo]) -> tuple[tuple[object, ...], ...]:
    """Return a canonical comparable signature for a monitor configuration."""
    return tuple(
        sorted(
            (
                m.identifier,
                m.resolution_width,
                m.resolution_height,
                m.monitor_position_x,
                m.monitor_position_y,
                m.primary_monitor,
                m.scale_percent,
            )
            for m in monitors
        )
    )


class MonitorManager:
    """Detects monitor configuration changes and persists topology snapshots."""

    def __init__(
        self,
        provider: MonitorProvider,
        repository: StatsRepository,
    ) -> None:
        self._provider = provider
        self._repository = repository
        self._lock = threading.Lock()
        self._current_monitors: list[MonitorInfo] = []
        self._last_signature: tuple[tuple[object, ...], ...] | None = None

    def get_monitors(self) -> list[MonitorInfo]:
        """Return the last known monitor list (refreshing if not yet queried)."""
        with self._lock:
            if self._last_signature is not None:
                return list(self._current_monitors)
        monitors, _ = self.refresh()
        return monitors

    def get_virtual_bounds(self) -> VirtualDesktopBounds:
        """Return virtual desktop bounds for the active monitors."""
        return compute_virtual_bounds(self.get_monitors())

    def refresh(self, *, force_record: bool = False) -> tuple[list[MonitorInfo], bool]:
        """Query current monitors and persist a snapshot when topology changes.

        Returns ``(monitors, changed)`` where ``changed`` is True if the topology
        differs from the previously observed in-memory signature.
        """
        monitors = self._provider.get_monitors()
        sig = topology_signature(monitors)

        with self._lock:
            changed = self._last_signature is not None and sig != self._last_signature
            is_first_observation = self._last_signature is None
            self._current_monitors = list(monitors)
            self._last_signature = sig

        should_persist = bool(monitors) and (force_record or changed)
        if is_first_observation and monitors and not should_persist:
            existing = self._repository.get_latest_monitor_configurations()
            if topology_signature(existing) != sig:
                should_persist = True

        if should_persist:
            detected_at = datetime.now(timezone.utc).isoformat()
            self._repository.record_monitor_configuration(monitors, detected_at)
            logger.info(
                "Recorded monitor topology (%d monitor(s), changed=%s)",
                len(monitors),
                changed,
            )

        return list(monitors), changed
