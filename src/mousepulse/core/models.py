"""Core domain models and interfaces for MousePulse."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date
from enum import Enum


class MouseEventType(str, Enum):
    """Supported system-wide mouse event types."""

    MOVE = "move"
    LEFT_DOWN = "left_down"
    RIGHT_DOWN = "right_down"
    MIDDLE_DOWN = "middle_down"
    WHEEL_V = "wheel_v"
    WHEEL_H = "wheel_h"


class TrackingState(str, Enum):
    """Lifecycle state of the tracking coordinator."""

    STOPPED = "stopped"
    RUNNING = "running"
    PAUSED = "paused"


class ActivityState(str, Enum):
    """User mouse activity state."""

    ACTIVE = "active"
    IDLE = "idle"
    PAUSED = "paused"
    SUSPENDED = "suspended"


@dataclass(frozen=True, slots=True)
class RawMouseEvent:
    """Ephemeral raw mouse event passed from the input backend to the processor."""

    timestamp_ms: int
    event_type: MouseEventType
    x: int
    y: int
    wheel_delta: int = 0
    injected: bool = False


@dataclass(frozen=True, slots=True)
class MonitorInfo:
    """Snapshot of a connected physical or virtual display."""

    identifier: str
    resolution_width: int
    resolution_height: int
    monitor_position_x: int
    monitor_position_y: int
    primary_monitor: bool
    scale_percent: int | None = None


@dataclass(frozen=True, slots=True)
class AppIdentity:
    """Privacy-preserving identity of a foreground Windows application."""

    application_name: str
    process_identifier: int
    executable_name: str = ""


@dataclass(frozen=True)
class DailyStats:
    """Aggregated statistics for a single calendar day."""

    date: date
    total_distance_px: float = 0.0
    total_left_clicks: int = 0
    total_right_clicks: int = 0
    total_middle_clicks: int = 0
    total_scroll_events: int = 0
    total_scroll_delta: int = 0
    active_time_seconds: float = 0.0
    idle_time_seconds: float = 0.0
    movement_event_count: int = 0

    @property
    def total_clicks(self) -> int:
        return self.total_left_clicks + self.total_right_clicks + self.total_middle_clicks


@dataclass(frozen=True)
class HourlyStats:
    """Aggregated statistics for a single hour bucket of a calendar day."""

    date: date
    hour: int
    distance_px: float = 0.0
    click_count: int = 0
    scroll_events: int = 0
    active_time_seconds: float = 0.0
    idle_time_seconds: float = 0.0


@dataclass(frozen=True)
class AppUsageStats:
    """Aggregated foreground and mouse-active durations for an application."""

    date: date
    application_name: str
    process_identifier: int
    executable_name: str = ""
    foreground_duration_seconds: float = 0.0
    active_mouse_duration_seconds: float = 0.0
    distance_px: float = 0.0
    click_count: int = 0


@dataclass(slots=True)
class DailyDelta:
    """Mutable delta accumulated in memory before flushing to SQLite."""

    distance_px: float = 0.0
    left_clicks: int = 0
    right_clicks: int = 0
    middle_clicks: int = 0
    scroll_events: int = 0
    scroll_delta: int = 0
    active_time_seconds: float = 0.0
    idle_time_seconds: float = 0.0
    movement_event_count: int = 0


@dataclass(slots=True)
class HourlyDelta:
    """Mutable hourly delta accumulated in memory before flushing to SQLite."""

    distance_px: float = 0.0
    click_count: int = 0
    scroll_events: int = 0
    active_time_seconds: float = 0.0
    idle_time_seconds: float = 0.0


@dataclass(slots=True)
class AppUsageDelta:
    """Mutable per-application delta accumulated in memory before flushing to SQLite."""

    executable_name: str = ""
    foreground_duration_seconds: float = 0.0
    active_mouse_duration_seconds: float = 0.0
    distance_px: float = 0.0
    click_count: int = 0


@dataclass
class MetricsDelta:
    """Batch of aggregated increments across daily, hourly, and application tables."""

    daily: dict[date, DailyDelta] = field(default_factory=dict)
    hourly: dict[tuple[date, int], HourlyDelta] = field(default_factory=dict)
    app_usage: dict[tuple[date, str, int], AppUsageDelta] = field(default_factory=dict)

    def is_empty(self) -> bool:
        return not self.daily and not self.hourly and not self.app_usage
