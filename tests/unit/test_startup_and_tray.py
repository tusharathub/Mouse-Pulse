"""Unit tests for Windows startup registry integration, system tray, and background lifecycle."""

from __future__ import annotations

import os
import sys
from pathlib import Path
from queue import SimpleQueue
from unittest.mock import patch

import pytest
from PySide6.QtWidgets import QApplication

from mousepulse.config import AppConfig, UserSettings
from mousepulse.core.models import MouseEventType, RawMouseEvent, TrackingState
from mousepulse.core.service import TrackingService
from mousepulse.storage.database import DatabaseManager
from mousepulse.storage.repository import StatsRepository
from mousepulse.ui.main_window import MainWindow
from mousepulse.ui.tray import MousePulseTrayController, create_app_icon
from mousepulse.win32.startup import (
    build_startup_command,
    is_windows_startup_enabled,
    set_windows_startup,
)


class _DummyBackend:
    def __init__(self) -> None:
        self.running = False
        self.queue: SimpleQueue[RawMouseEvent] | None = None

    def start(self, event_queue: SimpleQueue[RawMouseEvent]) -> None:
        self.queue = event_queue
        self.running = True

    def stop(self) -> None:
        self.running = False

    def is_healthy(self) -> bool:
        return self.running


def test_build_startup_command_frozen_and_pythonw(tmp_path: Path) -> None:
    frozen_cmd = build_startup_command(r"C:\Program Files\MousePulse\MousePulse.exe", frozen=True)
    assert frozen_cmd == r'"C:\Program Files\MousePulse\MousePulse.exe" --minimized'

    py_dir = tmp_path / "py"
    py_dir.mkdir()
    py_exe = py_dir / "python.exe"
    pyw_exe = py_dir / "pythonw.exe"
    py_exe.write_text("", encoding="utf-8")
    pyw_exe.write_text("", encoding="utf-8")

    script_cmd = build_startup_command(str(py_exe), frozen=False, minimized=True)
    assert script_cmd == f'"{pyw_exe}" -m mousepulse --minimized'

    no_min = build_startup_command(str(py_exe), frozen=False, minimized=False)
    assert no_min == f'"{pyw_exe}" -m mousepulse'


def test_windows_startup_registry_roundtrip_with_winreg_stub(monkeypatch: pytest.MonkeyPatch) -> None:
    store: dict[tuple[str, str], str] = {}

    class _FakeKey:
        def __init__(self, subkey: str) -> None:
            self.subkey = subkey

        def __enter__(self) -> _FakeKey:
            return self

        def __exit__(self, *args: object) -> None:
            return None

    class _FakeWinReg:
        HKEY_CURRENT_USER = object()
        KEY_READ = 1
        KEY_SET_VALUE = 2
        REG_SZ = 1

        @staticmethod
        def CreateKeyEx(_root: object, subkey: str, _reserved: int, _access: int) -> _FakeKey:
            return _FakeKey(subkey)

        @staticmethod
        def OpenKey(_root: object, subkey: str, _reserved: int, _access: int) -> _FakeKey:
            if not any(k[0] == subkey for k in store):
                raise FileNotFoundError(subkey)
            return _FakeKey(subkey)

        @staticmethod
        def SetValueEx(key: _FakeKey, name: str, _reserved: int, _type: int, value: str) -> None:
            store[(key.subkey, name)] = value

        @staticmethod
        def QueryValueEx(key: _FakeKey, name: str) -> tuple[str, int]:
            if (key.subkey, name) not in store:
                raise FileNotFoundError(name)
            return store[(key.subkey, name)], 1

        @staticmethod
        def DeleteValue(key: _FakeKey, name: str) -> None:
            if (key.subkey, name) not in store:
                raise FileNotFoundError(name)
            del store[(key.subkey, name)]

    monkeypatch.setitem(sys.modules, "winreg", _FakeWinReg)

    test_subkey = r"Software\Microsoft\Windows\CurrentVersion\Run"
    value_name = "MousePulse"

    assert is_windows_startup_enabled(value_name=value_name, subkey=test_subkey) is False
    set_windows_startup(
        True,
        command=r'"C:\Program Files\MousePulse\MousePulse.exe" --minimized',
        value_name=value_name,
        subkey=test_subkey,
    )
    assert is_windows_startup_enabled(value_name=value_name, subkey=test_subkey) is True
    assert store[(test_subkey, value_name)] == r'"C:\Program Files\MousePulse\MousePulse.exe" --minimized'

    set_windows_startup(False, value_name=value_name, subkey=test_subkey)
    assert is_windows_startup_enabled(value_name=value_name, subkey=test_subkey) is False
    # Idempotent disable when key is already missing
    set_windows_startup(False, value_name=value_name, subkey=test_subkey)


def test_tray_controller_icons_menu_and_minimize_to_tray(tmp_path: Path) -> None:
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    app = QApplication.instance() or QApplication([])

    for state in TrackingState:
        icon = create_app_icon(state)
        assert not icon.isNull()

    config = AppConfig.from_data_dir(tmp_path)
    config.ensure_directories()
    repo = StatsRepository(DatabaseManager(config.db_path))
    repo.initialize()
    service = TrackingService(backend=_DummyBackend(), repository=repo)

    with patch.object(MousePulseTrayController, "is_available", new=True):
        window = MainWindow(
            config=config,
            settings=UserSettings(auto_start_tracking=True),
            repository=repo,
            dpi_mode="Per-Monitor V2",
            tracking_service=service,
            enable_tray=True,
        )
        window.show()
        app.processEvents()

        assert window.tray_controller is not None
        assert window.tray_controller.toggle_action.text() == "Pause Tracking"
        assert "Tracking Active" in window.tray_controller._tray.toolTip()
        assert window._refresh_timer.isActive() is True

        # Closing window hides to tray and pauses UI timer while tracking keeps running
        window.close()
        app.processEvents()
        assert window.isVisible() is False
        assert window._refresh_timer.isActive() is False
        assert service.state == TrackingState.RUNNING

        # Restoring from tray re-enables UI refresh timer
        window.restore_from_tray()
        app.processEvents()
        assert window.isVisible() is True
        assert window._refresh_timer.isActive() is True

        # Explicit quit flushes & stops tracking cleanly
        window.request_quit()
        app.processEvents()
        assert service.state == TrackingState.STOPPED
