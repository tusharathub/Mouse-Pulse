"""Windows-specific Win32 integration helpers."""

from mousepulse.win32.dpi import (
    enable_per_monitor_dpi_awareness,
    set_thread_per_monitor_dpi_awareness,
)
from mousepulse.win32.foreground import Win32ForegroundAppProvider
from mousepulse.win32.monitors import Win32MonitorProvider
from mousepulse.win32.mouse_hook import LowLevelMouseHookBackend
from mousepulse.win32.power_events import Win32SystemEventMonitor
from mousepulse.win32.startup import (
    build_startup_command,
    is_windows_startup_enabled,
    set_windows_startup,
)

__all__ = [
    "LowLevelMouseHookBackend",
    "Win32ForegroundAppProvider",
    "Win32MonitorProvider",
    "Win32SystemEventMonitor",
    "build_startup_command",
    "enable_per_monitor_dpi_awareness",
    "is_windows_startup_enabled",
    "set_thread_per_monitor_dpi_awareness",
    "set_windows_startup",
]
