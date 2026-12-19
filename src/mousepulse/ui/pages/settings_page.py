"""Interactive Settings, CSV export, retention pruning, and data wipe page."""

from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

from PySide6.QtWidgets import (
    QCheckBox,
    QFileDialog,
    QFormLayout,
    QFrame,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QSpinBox,
    QVBoxLayout,
    QWidget,
)

from mousepulse.config import AppConfig, UserSettings, save_settings
from mousepulse.core.service import TrackingService
from mousepulse.storage.repository import StatsRepository
from mousepulse.win32.startup import set_windows_startup


class SettingsPage(QWidget):
    """Provides local preferences, CSV export, retention pruning, and full data deletion."""

    def __init__(
        self,
        config: AppConfig,
        settings: UserSettings,
        repository: StatsRepository,
        tracking_service: TrackingService | None = None,
        on_data_changed: Callable[[], None] | None = None,
        startup_setter: Callable[[bool], None] | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._config = config
        self._settings = settings
        self._repository = repository
        self._tracking_service = tracking_service
        self._on_data_changed = on_data_changed
        self._startup_setter = startup_setter or set_windows_startup
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(14)

        prefs_card = QFrame(self)
        prefs_card.setObjectName("SurfaceCard")
        prefs_layout = QVBoxLayout(prefs_card)
        prefs_layout.setContentsMargins(18, 16, 18, 16)
        prefs_layout.setSpacing(12)

        prefs_title = QLabel("Tracking & Storage Preferences", prefs_card)
        prefs_title.setObjectName("SectionTitle")
        prefs_layout.addWidget(prefs_title)

        form = QFormLayout()
        form.setSpacing(10)

        self.auto_start_check = QCheckBox(
            "Start tracking automatically when MousePulse opens", prefs_card
        )
        self.auto_start_check.setChecked(self._settings.auto_start_tracking)
        form.addRow("Auto-Start Tracking:", self.auto_start_check)

        self.start_windows_check = QCheckBox(
            "Start MousePulse automatically when signing in to Windows", prefs_card
        )
        self.start_windows_check.setChecked(self._settings.start_with_windows)
        form.addRow("Windows Startup:", self.start_windows_check)

        self.idle_spin = QSpinBox(prefs_card)
        self.idle_spin.setRange(5, 3600)
        self.idle_spin.setSuffix(" seconds")
        self.idle_spin.setMaximumWidth(200)
        self.idle_spin.setValue(self._settings.idle_threshold_seconds)
        form.addRow("Idle Threshold:", self.idle_spin)

        self.retention_spin = QSpinBox(prefs_card)
        self.retention_spin.setRange(0, 3650)
        self.retention_spin.setSpecialValueText("Keep forever (0 days)")
        self.retention_spin.setSuffix(" days")
        self.retention_spin.setMaximumWidth(200)
        self.retention_spin.setValue(self._settings.retention_days)
        form.addRow("Data Retention:", self.retention_spin)

        prefs_layout.addLayout(form)

        btn_row = QHBoxLayout()
        btn_row.setSpacing(10)

        self.save_button = QPushButton("Save Settings", prefs_card)
        self.save_button.setObjectName("PrimaryButton")
        self.save_button.clicked.connect(self.save_current_settings)
        btn_row.addWidget(self.save_button)

        self.prune_button = QPushButton("Apply Retention Now", prefs_card)
        self.prune_button.setObjectName("SecondaryButton")
        self.prune_button.clicked.connect(self.apply_retention_now)
        btn_row.addWidget(self.prune_button)

        btn_row.addStretch(1)
        prefs_layout.addLayout(btn_row)
        layout.addWidget(prefs_card)

        data_card = QFrame(self)
        data_card.setObjectName("SurfaceCard")
        data_layout = QVBoxLayout(data_card)
        data_layout.setContentsMargins(18, 16, 18, 16)
        data_layout.setSpacing(12)

        data_title = QLabel("Local Data Management", data_card)
        data_title.setObjectName("SectionTitle")
        data_layout.addWidget(data_title)

        paths_label = QLabel(
            f"• SQLite Database: {self._config.db_path}\n"
            f"• Settings File: {self._config.settings_path}\n"
            f"• Log Directory: {self._config.log_dir}",
            data_card,
        )
        paths_label.setObjectName("KpiSubtitle")
        paths_label.setWordWrap(True)
        data_layout.addWidget(paths_label)

        actions_row = QHBoxLayout()
        actions_row.setSpacing(10)

        self.export_button = QPushButton("Export Data to CSV...", data_card)
        self.export_button.setObjectName("SecondaryButton")
        self.export_button.clicked.connect(self._on_export_csv)
        actions_row.addWidget(self.export_button)

        self.clear_button = QPushButton("Clear All Stored Data", data_card)
        self.clear_button.setObjectName("DangerButton")
        self.clear_button.clicked.connect(self._on_clear_data)
        actions_row.addWidget(self.clear_button)

        actions_row.addStretch(1)
        data_layout.addLayout(actions_row)

        self.feedback_label = QLabel("", data_card)
        self.feedback_label.setObjectName("KpiSubtitle")
        self.feedback_label.setWordWrap(True)
        data_layout.addWidget(self.feedback_label)

        layout.addWidget(data_card)
        layout.addStretch(1)

    def save_current_settings(self) -> UserSettings:
        """Persist updated preferences to JSON and update active engine parameters."""
        updated = UserSettings(
            auto_start_tracking=self.auto_start_check.isChecked(),
            start_with_windows=self.start_windows_check.isChecked(),
            idle_threshold_seconds=self.idle_spin.value(),
            retention_days=self.retention_spin.value(),
        ).normalized()

        save_settings(self._config.settings_path, updated)
        self._settings.auto_start_tracking = updated.auto_start_tracking
        self._settings.start_with_windows = updated.start_with_windows
        self._settings.idle_threshold_seconds = updated.idle_threshold_seconds
        self._settings.retention_days = updated.retention_days

        if self._tracking_service is not None:
            self._tracking_service.set_idle_threshold(updated.idle_threshold_seconds)

        startup_note = ""
        try:
            self._startup_setter(updated.start_with_windows)
        except Exception as exc:
            startup_note = f" (Windows startup update skipped: {exc})"

        self.feedback_label.setText(
            f"Settings saved (idle threshold: {updated.idle_threshold_seconds}s, "
            f"retention: {updated.retention_days} days).{startup_note}"
        )
        if self._on_data_changed is not None:
            self._on_data_changed()
        return updated

    def apply_retention_now(self) -> int:
        """Delete records older than the configured retention period."""
        days = self.retention_spin.value()
        if days <= 0:
            self.feedback_label.setText("Retention is set to 0 (keep forever); no records removed.")
            return 0
        if self._tracking_service is not None:
            self._tracking_service.flush_now()
        deleted = self._repository.apply_retention(days)
        self.feedback_label.setText(f"Retention applied ({days} days): removed {deleted} old row(s).")
        if self._on_data_changed is not None:
            self._on_data_changed()
        return deleted

    def export_csv_to_dir(self, output_dir: Path) -> list[Path]:
        """Flush buffered deltas and export all tables as CSV files into ``output_dir``."""
        if self._tracking_service is not None:
            self._tracking_service.flush_now()
        files = self._repository.export_csv(output_dir)
        self.feedback_label.setText(
            f"Exported {len(files)} CSV file(s) to {output_dir}."
        )
        return files

    def clear_all_data_confirmed(self) -> None:
        """Wipe all buffered and persisted activity records."""
        if self._tracking_service is not None:
            self._tracking_service.clear_all_data()
        else:
            self._repository.clear_all_data()
        self.feedback_label.setText("All stored cursor and application statistics were cleared.")
        if self._on_data_changed is not None:
            self._on_data_changed()

    def _on_export_csv(self) -> None:
        chosen = QFileDialog.getExistingDirectory(
            self,
            "Choose Folder for CSV Export",
            str(self._config.data_dir),
        )
        if chosen:
            self.export_csv_to_dir(Path(chosen))

    def _on_clear_data(self) -> None:
        reply = QMessageBox.warning(
            self,
            "Clear All Stored Data",
            "This will permanently delete all locally stored cursor distance, click, "
            "application usage, and monitor history from SQLite.\n\nContinue?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.Cancel,
            QMessageBox.StandardButton.Cancel,
        )
        if reply == QMessageBox.StandardButton.Yes:
            self.clear_all_data_confirmed()
