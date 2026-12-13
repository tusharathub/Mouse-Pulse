"""Core domain package for MousePulse."""

from mousepulse.core.aggregator import EventProcessor, PendingMetricsBuffer
from mousepulse.core.distance import DistanceCalculator
from mousepulse.core.interfaces import MouseInputBackend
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
from mousepulse.core.service import TrackingService

__all__ = [
    "ActivityState",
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
    "MouseEventType",
    "MouseInputBackend",
    "PendingMetricsBuffer",
    "RawMouseEvent",
    "TrackingService",
    "TrackingState",
]
