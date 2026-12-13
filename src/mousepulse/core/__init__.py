"""Core domain package for MousePulse."""

from mousepulse.core.activity import (
    ActivitySegment,
    ActivityStateMachine,
    split_interval_by_hour,
)
from mousepulse.core.aggregator import EventProcessor, PendingMetricsBuffer
from mousepulse.core.analytics import (
    PeriodReport,
    aggregate_monthly_reports,
    aggregate_weekly_reports,
    fill_missing_days,
    fill_missing_hours,
    format_duration,
)
from mousepulse.core.distance import DistanceCalculator
from mousepulse.core.foreground import NO_FOREGROUND_APP, friendly_app_name
from mousepulse.core.interfaces import (
    ForegroundAppProvider,
    MonitorProvider,
    MouseInputBackend,
    SystemEventMonitor,
)
from mousepulse.core.models import (
    ActivityState,
    AppIdentity,
    AppUsageDelta,
    AppUsageStats,
    DailyDelta,
    DailyStats,
    HourlyDelta,
    HourlyStats,
    MetricsDelta,
    MonitorInfo,
    MouseEventType,
    RawMouseEvent,
    TrackingState,
)
from mousepulse.core.monitors import (
    MonitorManager,
    VirtualDesktopBounds,
    compute_virtual_bounds,
    topology_signature,
)
from mousepulse.core.service import TrackingService

__all__ = [
    "ActivitySegment",
    "ActivityState",
    "ActivityStateMachine",
    "AppIdentity",
    "AppUsageDelta",
    "AppUsageStats",
    "DailyDelta",
    "DailyStats",
    "DistanceCalculator",
    "EventProcessor",
    "ForegroundAppProvider",
    "HourlyDelta",
    "HourlyStats",
    "MetricsDelta",
    "MonitorInfo",
    "MonitorManager",
    "MonitorProvider",
    "MouseEventType",
    "MouseInputBackend",
    "NO_FOREGROUND_APP",
    "PendingMetricsBuffer",
    "PeriodReport",
    "RawMouseEvent",
    "SystemEventMonitor",
    "TrackingService",
    "TrackingState",
    "VirtualDesktopBounds",
    "aggregate_monthly_reports",
    "aggregate_weekly_reports",
    "compute_virtual_bounds",
    "fill_missing_days",
    "fill_missing_hours",
    "format_duration",
    "friendly_app_name",
    "split_interval_by_hour",
    "topology_signature",
]
