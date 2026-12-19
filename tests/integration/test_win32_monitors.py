"""Windows integration smoke tests for monitor enumeration and display event window."""

from __future__ import annotations

import ctypes
import ctypes.wintypes as wt
import sys
import threading

import pytest

from mousepulse.win32.monitors import Win32MonitorProvider
from mousepulse.win32.power_events import (
    PBT_APMRESUMESUSPEND,
    PBT_APMSUSPEND,
    WM_DISPLAYCHANGE,
    WM_ENDSESSION,
    WM_POWERBROADCAST,
    WM_WTSSESSION_CHANGE,
    WTS_SESSION_LOCK,
    WTS_SESSION_UNLOCK,
    Win32SystemEventMonitor,
)


@pytest.mark.skipif(sys.platform != "win32", reason="Windows-only monitor enumeration test")
def test_win32_monitor_provider_enumerates_active_displays() -> None:
    monitors = Win32MonitorProvider().get_monitors()
    assert len(monitors) >= 1
    assert any(m.primary_monitor for m in monitors)
    for m in monitors:
        assert m.identifier
        assert m.resolution_width > 0
        assert m.resolution_height > 0


@pytest.mark.skipif(sys.platform != "win32", reason="Windows-only system event window test")
def test_win32_system_event_monitor_dispatches_display_change() -> None:
    fired = threading.Event()
    monitor = Win32SystemEventMonitor(on_display_change=fired.set)
    monitor.start()
    try:
        assert monitor.is_running() is True
        assert monitor._hwnd is not None

        user32 = ctypes.WinDLL("user32", use_last_error=True)
        user32.PostMessageW.argtypes = [wt.HWND, wt.UINT, wt.WPARAM, wt.LPARAM]
        user32.PostMessageW.restype = wt.BOOL
        assert user32.PostMessageW(monitor._hwnd, WM_DISPLAYCHANGE, 32, 0)

        assert fired.wait(timeout=2.0) is True
    finally:
        monitor.stop()

    assert monitor.is_running() is False


@pytest.mark.skipif(sys.platform != "win32", reason="Windows-only system event window test")
def test_win32_system_event_monitor_dispatches_power_and_session_events() -> None:
    events: list[str] = []
    done = threading.Event()

    def record(name: str) -> None:
        events.append(name)
        if len(events) >= 4:
            done.set()

    monitor = Win32SystemEventMonitor(
        on_power_suspend=lambda: record("suspend"),
        on_power_resume=lambda: record("resume"),
        on_session_lock=lambda: record("lock"),
        on_session_unlock=lambda: record("unlock"),
        on_system_shutdown=lambda: record("shutdown"),
    )
    monitor.start()
    try:
        assert monitor._hwnd is not None
        user32 = ctypes.WinDLL("user32", use_last_error=True)
        user32.PostMessageW.argtypes = [wt.HWND, wt.UINT, wt.WPARAM, wt.LPARAM]
        user32.PostMessageW.restype = wt.BOOL

        user32.PostMessageW(monitor._hwnd, WM_POWERBROADCAST, PBT_APMSUSPEND, 0)
        user32.PostMessageW(monitor._hwnd, WM_POWERBROADCAST, PBT_APMRESUMESUSPEND, 0)
        user32.PostMessageW(monitor._hwnd, WM_WTSSESSION_CHANGE, WTS_SESSION_LOCK, 0)
        user32.PostMessageW(monitor._hwnd, WM_WTSSESSION_CHANGE, WTS_SESSION_UNLOCK, 0)
        user32.PostMessageW(monitor._hwnd, WM_ENDSESSION, 1, 0)

        assert done.wait(timeout=2.0) is True
        # Wait briefly for shutdown event as well
        deadline = __import__("time").monotonic() + 1.0
        while "shutdown" not in events and __import__("time").monotonic() < deadline:
            __import__("time").sleep(0.01)
        assert events == ["suspend", "resume", "lock", "unlock", "shutdown"]
    finally:
        monitor.stop()
