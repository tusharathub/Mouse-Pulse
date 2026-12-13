"""Unit tests for privacy-safe foreground application naming and attribution."""

from __future__ import annotations

import inspect
from datetime import datetime

import pytest

from mousepulse.core.activity import ActivityStateMachine
from mousepulse.core.aggregator import EventProcessor
from mousepulse.core.foreground import friendly_app_name
from mousepulse.core.models import AppIdentity, MouseEventType, RawMouseEvent
from mousepulse.win32 import foreground as win32_foreground


def test_friendly_app_name_maps_known_shell_and_custom_executables() -> None:
    assert friendly_app_name("chrome.exe") == "Google Chrome"
    assert friendly_app_name("Code.exe") == "VS Code"
    assert friendly_app_name("EXCEL.EXE") == "Microsoft Excel"
    assert friendly_app_name("Photoshop.exe") == "Adobe Photoshop"

    assert friendly_app_name("explorer.exe", "Progman") == "Windows Desktop"
    assert friendly_app_name("explorer.exe", "WorkerW") == "Windows Desktop"
    assert friendly_app_name("explorer.exe", "Shell_TrayWnd") == "Windows Taskbar"
    assert friendly_app_name("explorer.exe", "CabinetWClass") == "File Explorer"

    assert friendly_app_name("my_custom-app.exe") == "My Custom App"
    assert friendly_app_name("Obsidian.exe") == "Obsidian"


def test_win32_foreground_module_never_calls_get_window_text() -> None:
    source = inspect.getsource(win32_foreground)
    assert "GetWindowText" not in source


def test_event_processor_separates_foreground_and_mouse_active_duration_across_apps() -> None:
    sm = ActivityStateMachine(idle_threshold_seconds=30.0)
    proc = EventProcessor(activity_machine=sm)
    t0 = datetime(2026, 12, 13, 14, 0, 0).timestamp()
    day = datetime(2026, 12, 13).date()

    vscode = AppIdentity("VS Code", 101, "Code.exe")
    chrome = AppIdentity("Google Chrome", 202, "chrome.exe")

    proc.start_activity(t0, app=vscode)
    proc.process_event(RawMouseEvent(int(t0 * 1000), MouseEventType.MOVE, 0, 0))
    proc.process_event(RawMouseEvent(int(t0 * 1000), MouseEventType.MOVE, 60, 80))  # 100 px
    proc.process_event(RawMouseEvent(int((t0 + 10.0) * 1000), MouseEventType.LEFT_DOWN, 60, 80))

    # Switch to Chrome at t0 + 20s: VS Code gets 20s foreground & 20s mouse-active.
    proc.set_foreground_app(chrome, t0 + 20.0)

    # Stay in Chrome without touching mouse until t0 + 70s (50s total in Chrome):
    # Last mouse event was at t0 + 10s, idle threshold = 30s -> idle deadline at t0 + 40s.
    # So Chrome gets 20s active (t0+20..t0+40) + 30s idle (t0+40..t0+70) = 50s foreground.
    proc.pause_activity(t0 + 70.0)

    apps = proc.buffer.snapshot_app_usage_pending(day, day)
    assert apps["VS Code"].foreground_duration_seconds == pytest.approx(20.0)
    assert apps["VS Code"].active_mouse_duration_seconds == pytest.approx(20.0)
    assert apps["VS Code"].distance_px == pytest.approx(100.0)
    assert apps["VS Code"].click_count == 1

    assert apps["Google Chrome"].foreground_duration_seconds == pytest.approx(50.0)
    assert apps["Google Chrome"].active_mouse_duration_seconds == pytest.approx(20.0)
    assert apps["Google Chrome"].distance_px == pytest.approx(0.0)
    assert apps["Google Chrome"].click_count == 0

    daily = proc.buffer.snapshot_daily_pending(day)
    assert daily.active_time_seconds == pytest.approx(40.0)
    assert daily.idle_time_seconds == pytest.approx(30.0)
