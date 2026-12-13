"""Headless/offscreen smoke test for the MousePulse PySide6 window and tracking controls."""

from __future__ import annotations

import os
from pathlib import Path
from queue import SimpleQueue

from PySide6.QtWidgets import QApplication

from mousepulse.config import AppConfig, UserSettings
from mousepulse.core.models import RawMouseEvent, TrackingState
from mousepulse.core.service import TrackingService
from mousepulse.storage.database import DatabaseManager
from mousepulse.storage.repository import StatsRepository
from mousepulse.ui.main_window import MainWindow


class _DummyBackend:
    def __init__(self) -> None:
        self.running = False

    def start(self, event_queue: SimpleQueue[RawMouseEvent]) -> None:
        self.running = True

    def stop(self) -> None:
        self.running = False

    def is_healthy(self) -> bool:
        return self.running


def test_main_window_initializes_and_controls_tracking(tmp_path: Path) -> None:
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    app = QApplication.instance() or QApplication([])

    config = AppConfig.from_data_dir(tmp_path)
    config.ensure_directories()
    repo = StatsRepository(DatabaseManager(config.db_path))
    repo.initialize()
    service = TrackingService(backend=_DummyBackend(), repository=repo)

    window = MainWindow(
        config=config,
        settings=UserSettings(auto_start_tracking=True),
        repository=repo,
        dpi_mode="Per-Monitor V2",
        tracking_service=service,
    )
    assert window.windowTitle().startswith("MousePulse")
    assert window.pages.count() == 5
    assert "DB OK" in window.statusBar().currentMessage()
    assert service.state == TrackingState.RUNNING
    assert window.toggle_tracking_button.text() == "Pause Tracking"

    window.toggle_tracking_button.click()
    assert service.state == TrackingState.PAUSED
    assert window.toggle_tracking_button.text() == "Resume Tracking"

    window.toggle_tracking_button.click()
    assert service.state == TrackingState.RUNNING

    window.stop_tracking_button.click()
    assert service.state == TrackingState.STOPPED
    assert window.toggle_tracking_button.text() == "Start Tracking"

    window.nav_list.setCurrentRow(4)
    assert window.header_title.text() == "Settings"
    assert window.pages.currentIndex() == 4

    window.close()
    app.processEvents()
