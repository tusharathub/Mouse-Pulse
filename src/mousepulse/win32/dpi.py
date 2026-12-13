"""Windows DPI awareness configuration helpers."""

from __future__ import annotations

import ctypes
import logging
import sys

logger = logging.getLogger("mousepulse.win32.dpi")

# Windows DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2 (-4)
DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2 = ctypes.c_void_p(-4)
# Fallback: PROCESS_PER_MONITOR_DPI_AWARE = 2
PROCESS_PER_MONITOR_DPI_AWARE = 2


def enable_per_monitor_dpi_awareness() -> str:
    """Configure Per-Monitor V2 DPI awareness for consistent physical-pixel coordinates.

    Must be called at startup before creating QApplication or Win32 windows.
    Returns a human-readable string describing the active DPI awareness mode.
    """
    if sys.platform != "win32":
        return "Non-Windows (DPI N/A)"

    try:
        user32 = ctypes.WinDLL("user32", use_last_error=True)
        set_ctx = getattr(user32, "SetProcessDpiAwarenessContext", None)
        if set_ctx is not None:
            set_ctx.argtypes = [ctypes.c_void_p]
            set_ctx.restype = ctypes.c_bool
            if set_ctx(DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2):
                return "Per-Monitor V2"
            err = ctypes.get_last_error()
            # ERROR_ACCESS_DENIED (5) means awareness was already set by Qt/manifest/host.
            if err == 5:
                return "Per-Monitor V2 (pre-configured)"
            logger.debug("SetProcessDpiAwarenessContext returned False (err=%s)", err)
    except OSError as exc:
        logger.debug("SetProcessDpiAwarenessContext unavailable: %s", exc)

    try:
        shcore = ctypes.WinDLL("shcore", use_last_error=True)
        hr = shcore.SetProcessDpiAwareness(PROCESS_PER_MONITOR_DPI_AWARE)
        if hr in (0, -2147024891):  # S_OK or E_ACCESSDENIED (already set)
            return "Per-Monitor V1"
    except OSError as exc:
        logger.debug("SetProcessDpiAwareness unavailable: %s", exc)

    return "System Default"


def set_thread_per_monitor_dpi_awareness() -> bool:
    """Configure Per-Monitor V2 DPI awareness for the calling thread."""
    if sys.platform != "win32":
        return False
    try:
        user32 = ctypes.WinDLL("user32", use_last_error=True)
        set_thread_ctx = getattr(user32, "SetThreadDpiAwarenessContext", None)
        if set_thread_ctx is None:
            return False
        set_thread_ctx.argtypes = [ctypes.c_void_p]
        set_thread_ctx.restype = ctypes.c_void_p
        prev = set_thread_ctx(DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2)
        return bool(prev)
    except OSError as exc:
        logger.debug("SetThreadDpiAwarenessContext unavailable: %s", exc)
        return False
