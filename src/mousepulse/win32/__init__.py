"""Windows-specific Win32 integration helpers."""

from mousepulse.win32.dpi import (
    enable_per_monitor_dpi_awareness,
    set_thread_per_monitor_dpi_awareness,
)
from mousepulse.win32.mouse_hook import LowLevelMouseHookBackend

__all__ = [
    "LowLevelMouseHookBackend",
    "enable_per_monitor_dpi_awareness",
    "set_thread_per_monitor_dpi_awareness",
]
