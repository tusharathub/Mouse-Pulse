"""Headless/offscreen smoke tests for the MousePulse PySide6 dashboard and pages."""

from __future__ import annotations

import os
from datetime import date, timedelta
from pathlib import Path
from queue import SimpleQueue

import pytest
from PySide6.QtWidgets import QApplication

from mousepulse.config import AppConfig, UserSettings, load_settings
from mousepulse.core.models import (
    AppUsageDelta,
    DailyDelta,
    HourlyDelta,
    MetricsDelta,
    RawMouseEvent,
    TrackingState,
)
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


def test_main_window_dashboard_charts_apps_history_and_settings(tmp_path: Path) -> None:
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    app = QApplication.instance() or QApplication([])

    config = AppConfig.from_data_dir(tmp_path)
    config.ensure_directories()
    repo = StatsRepository(DatabaseManager(config.db_path))
    repo.initialize()

    today = date.today()
    yesterday = today - timedelta(days=1)
    old_day = today - timedelta(days=400)
    repo.flush_delta(
        MetricsDelta(
            daily={
                today: DailyDelta(distance_px=1500.0, left_clicks=25, active_time_seconds=120.0),
                yesterday: DailyDelta(distance_px=2200.0, left_clicks=40, active_time_seconds=180.0),
                old_day: DailyDelta(distance_px=500.0, left_clicks=5),
            },
            hourly={
                (today, 10): HourlyDelta(distance_px=1500.0, click_count=25, active_time_seconds=120.0),
            },
            app_usage={
                (today, "VS Code", 1001): AppUsageDelta(
                    executable_name="Code.exe",
                    foreground_duration_seconds=120.0,
                    active_mouse_duration_seconds=90.0,
                    distance_px=1500.0,
                    click_count=25,
                ),
            },
        )
    )

    service = TrackingService(backend=_DummyBackend(), repository=repo)
    window = MainWindow(
        config=config,
        settings=UserSettings(auto_start_tracking=True),
        repository=repo,
        dpi_mode="Per-Monitor V2",
        tracking_service=service,
        enable_tray=False,
    )
    startup_calls: list[bool] = []
    window.settings_page._startup_setter = startup_calls.append
    assert window.windowTitle().startswith("MousePulse")
    assert window.pages.count() == 5
    assert service.state == TrackingState.RUNNING

    # Exercise tracking controls
    window.toggle_tracking_button.click()
    assert service.state == TrackingState.PAUSED
    window.toggle_tracking_button.click()
    assert service.state == TrackingState.RUNNING
    window.stop_tracking_button.click()
    assert service.state == TrackingState.STOPPED

    # Switch to Activity Charts and test trend window change
    window.nav_list.setCurrentRow(1)
    assert window.header_title.text() == "Activity Charts"
    window.charts_page.trend_combo.setCurrentIndex(2)  # 30 days
    assert "1,500.0 px" in window.charts_page.summary_label.text()

    # Switch to Applications and verify seeded row
    window.nav_list.setCurrentRow(2)
    assert window.header_title.text() == "Applications"
    assert window.apps_page.apps_table.rowCount() == 1
    assert window.apps_page.apps_table.item(0, 0).text() == "VS Code"

    # Switch to History and exercise Daily / Weekly / Monthly modes
    window.nav_list.setCurrentRow(3)
    assert window.header_title.text() == "History"
    assert window.history_page.history_table.rowCount() >= 2
    window.history_page.granularity_combo.setCurrentIndex(1)  # Weekly
    assert window.history_page.history_table.rowCount() >= 1
    window.history_page.granularity_combo.setCurrentIndex(2)  # Monthly
    assert window.history_page.history_table.rowCount() >= 1

    # Switch to Settings and exercise save, CSV export, retention, and clear data
    window.nav_list.setCurrentRow(4)
    assert window.header_title.text() == "Settings"
    window.settings_page.idle_spin.setValue(90)
    window.settings_page.retention_spin.setValue(30)
    window.settings_page.start_windows_check.setChecked(True)
    window.settings_page.save_current_settings()
    persisted_settings = load_settings(config.settings_path)
    assert persisted_settings.idle_threshold_seconds == 90
    assert persisted_settings.retention_days == 30
    assert persisted_settings.start_with_windows is True
    assert startup_calls == [True]

    exported = window.settings_page.export_csv_to_dir(tmp_path / "csv_out")
    assert len(exported) == 4
    assert all(p.exists() for p in exported)

    deleted = window.settings_page.apply_retention_now()
    assert deleted >= 1
    assert repo.get_daily_summary(old_day).total_distance_px == pytest.approx(0.0)

    window.settings_page.clear_all_data_confirmed()
    assert repo.get_daily_summary(today).total_distance_px == pytest.approx(0.0)
    assert window.distance_value.text() == "0.0 px"

    # Switch back to Dashboard and verify responsive reflow & zero vertical clipping across sizes
    window.nav_list.setCurrentRow(0)
    window.show()

    window.resize(1280, 800)
    app.processEvents()
    assert window.privacy_tag.isVisible() is True
    assert window.dock_telemetry.isVisible() is True
    assert window.kpi_grid._current_cols == 4
    assert window.bento_split._is_horizontal is True

    window.resize(720, 500)
    app.processEvents()
    assert window.privacy_tag.isVisible() is False
    assert window.dock_telemetry.isVisible() is False
    assert window.kpi_grid._current_cols in (1, 2)
    assert window.bento_split._is_horizontal is False
    for card in (
        window.distance_card,
        window.clicks_card,
        window.active_card,
        window.idle_card,
    ):
        assert card.height() >= 106
        assert card.value_label.height() >= 30

    window.close()
    app.processEvents()
