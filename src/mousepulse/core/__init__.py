"""Core domain package for MousePulse."""

from mousepulse.core.activity import (
    ActivitySegment,
    ActivityStateMachine,
    split_interval_by_hour,
)
from mousepulse.core.aggregator import EventProcessor, PendingMetricsBuffer
from mousepulse.core.distance import DistanceCalculator
from mousepulse.core.interfaces import (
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
    "HourlyDelta",
    "HourlyStats",
    "MetricsDelta",
    "MonitorInfo",
    "MonitorManager",
    "MonitorProvider",
    "MouseEventType",
    "MouseInputBackend",
    "PendingMetricsBuffer",
    "RawMouseEvent",
    "SystemEventMonitor",
    "TrackingService",
    "TrackingState",
    "VirtualDesktopBounds",
    "compute_virtual_bounds",
    "split_interval_by_hour",
    "topology_signature",
]
