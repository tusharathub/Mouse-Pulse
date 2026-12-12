"""Headless/offscreen smoke test for the Phase 1 PySide6 shell."""

from __future__ import annotations

import os
from pathlib import Path

from PySide6.QtWidgets import QApplication

from mousepulse.config import AppConfig, UserSettings
from mousepulse.storage.database import DatabaseManager
from mousepulse.storage.repository import StatsRepository
from mousepulse.ui.main_window import MainWindow


def test_main_window_initializes_and_switches_pages(tmp_path: Path) -> None:
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    app = QApplication.instance() or QApplication([])

    config = AppConfig.from_data_dir(tmp_path)
    config.ensure_directories()
    repo = StatsRepository(DatabaseManager(config.db_path))
    repo.initialize()

    window = MainWindow(
        config=config,
        settings=UserSettings(),
        repository=repo,
        dpi_mode="Per-Monitor V2",
    )
    assert window.windowTitle().startswith("MousePulse")
    assert window.pages.count() == 5
    assert "DB OK" in window.statusBar().currentMessage()

    window.nav_list.setCurrentRow(4)
    assert window.header_title.text() == "Settings"
    assert window.pages.currentIndex() == 4

    window.close()
    app.processEvents()
