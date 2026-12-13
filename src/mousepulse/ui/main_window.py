"""PySide6 main window shell and live tracking controls for MousePulse."""

from __future__ import annotations

import logging
from datetime import date

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QCloseEvent
from PySide6.QtWidgets import (
    QAbstractItemView,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QPushButton,
    QStackedWidget,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from mousepulse.config import AppConfig, UserSettings
from mousepulse.core.models import ActivityState, AppUsageStats, DailyStats, TrackingState
from mousepulse.core.service import TrackingService
from mousepulse.storage.repository import StatsRepository

logger = logging.getLogger("mousepulse.ui.main_window")


def format_duration(seconds: float) -> str:
    """Format seconds into a compact human-readable duration string."""
    total = max(0, int(round(seconds)))
    hours, rem = divmod(total, 3600)
    minutes, secs = divmod(rem, 60)
    if hours > 0:
        return f"{hours}h {minutes}m {secs}s"
    if minutes > 0:
        return f"{minutes}m {secs}s"
    return f"{secs}s"


class MainWindow(QMainWindow):
    """Primary desktop window hosting navigation, live tracking controls, and analytics pages."""

    def __init__(
        self,
        config: AppConfig,
        settings: UserSettings,
        repository: StatsRepository,
        dpi_mode: str,
        tracking_service: TrackingService | None = None,
    ) -> None:
        super().__init__()
        self._config = config
        self._settings = settings
        self._repository = repository
        self._dpi_mode = dpi_mode
        self._tracking_service = tracking_service

        self.setWindowTitle(f"{config.app_name} v{config.version}")
        self.resize(1080, 720)
        self.setMinimumSize(880, 580)

        self._build_ui()

        self._refresh_timer = QTimer(self)
        self._refresh_timer.setInterval(250)
        self._refresh_timer.timeout.connect(self._refresh_dashboard)
        self._refresh_timer.start()

        if self._tracking_service is not None and self._settings.auto_start_tracking:
            try:
                self._tracking_service.start()
            except Exception as exc:
                logger.warning("Auto-start tracking failed: %s", exc)

        self._refresh_dashboard()

    def _build_ui(self) -> None:
        root = QWidget(self)
        root_layout = QHBoxLayout(root)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        # Left navigation rail
        sidebar = QFrame(root)
        sidebar.setObjectName("Sidebar")
        sidebar.setFixedWidth(215)
        sidebar_layout = QVBoxLayout(sidebar)
        sidebar_layout.setContentsMargins(14, 18, 14, 18)
        sidebar_layout.setSpacing(12)

        brand = QLabel("MousePulse", sidebar)
        brand.setObjectName("BrandTitle")
        sidebar_layout.addWidget(brand)

        subtitle = QLabel("Local Activity Analytics", sidebar)
        subtitle.setObjectName("BrandSubtitle")
        sidebar_layout.addWidget(subtitle)

        self.nav_list = QListWidget(sidebar)
        self.nav_list.setObjectName("NavList")
        for label in ("Dashboard", "Activity Charts", "Applications", "History", "Settings"):
            self.nav_list.addItem(QListWidgetItem(label))
        self.nav_list.setCurrentRow(0)
        sidebar_layout.addWidget(self.nav_list, stretch=1)

        privacy_badge = QLabel(
            "Local-First Privacy\n"
            "• Stored locally in SQLite\n"
            "• No keystroke logging\n"
            "• No screenshots\n"
            "• No raw coordinate logs",
            sidebar,
        )
        privacy_badge.setObjectName("PrivacyBadge")
        privacy_badge.setWordWrap(True)
        sidebar_layout.addWidget(privacy_badge)

        # Main content area
        content_container = QWidget(root)
        content_layout = QVBoxLayout(content_container)
        content_layout.setContentsMargins(24, 20, 24, 20)
        content_layout.setSpacing(16)

        header = QFrame(content_container)
        header.setObjectName("HeaderCard")
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(16, 12, 16, 12)
        header_layout.setSpacing(10)

        self.header_title = QLabel("Dashboard", header)
        self.header_title.setObjectName("PageTitle")
        header_layout.addWidget(self.header_title)
        header_layout.addStretch(1)

        self.tracking_pill = QLabel("Stopped", header)
        self.tracking_pill.setObjectName("StatusPill")
        header_layout.addWidget(self.tracking_pill)

        self.toggle_tracking_button = QPushButton("Start Tracking", header)
        self.toggle_tracking_button.setObjectName("PrimaryButton")
        self.toggle_tracking_button.clicked.connect(self._on_toggle_tracking)
        header_layout.addWidget(self.toggle_tracking_button)

        self.stop_tracking_button = QPushButton("Stop", header)
        self.stop_tracking_button.setObjectName("SecondaryButton")
        self.stop_tracking_button.clicked.connect(self._on_stop_tracking)
        header_layout.addWidget(self.stop_tracking_button)

        content_layout.addWidget(header)

        self.pages = QStackedWidget(content_container)
        self.pages.addWidget(self._build_dashboard_page())
        self.pages.addWidget(
            self._make_placeholder_page(
                "Activity Charts",
                "Hourly cursor distance, click volume, and daily movement trends will appear here in Phase 6.",
            )
        )
        self.pages.addWidget(self._build_applications_page())
        self.pages.addWidget(
            self._make_placeholder_page(
                "History",
                "Daily, weekly, and monthly reports will appear here in Phase 6.",
            )
        )
        self.pages.addWidget(
            self._make_placeholder_page(
                "Settings",
                f"Local Database: {self._config.db_path}\n"
                f"Log Directory: {self._config.log_dir}\n"
                f"Idle Threshold: {self._settings.idle_threshold_seconds}s\n"
                f"Data Retention: {self._settings.retention_days} days\n\n"
                "Interactive settings, CSV export, and data deletion controls will be wired in Phase 6–7.",
            )
        )

        content_layout.addWidget(self.pages, stretch=1)

        root_layout.addWidget(sidebar)
        root_layout.addWidget(content_container, stretch=1)
        self.setCentralWidget(root)

        self.nav_list.currentRowChanged.connect(self._on_nav_changed)
        self._apply_styles()

    def _build_dashboard_page(self) -> QWidget:
        page = QWidget(self.pages)
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(14)

        kpi_grid = QGridLayout()
        kpi_grid.setSpacing(12)

        self.distance_value, self.distance_sub = self._make_kpi_card(
            "Cursor Distance Today", "0.0 px", "Virtual desktop Euclidean pixels"
        )
        self.clicks_value, self.clicks_sub = self._make_kpi_card(
            "Total Clicks Today", "0", "L: 0  •  R: 0  •  M: 0"
        )
        self.scroll_value, self.scroll_sub = self._make_kpi_card(
            "Scroll Events Today", "0", "Total wheel delta: 0"
        )
        self.moves_value, self.moves_sub = self._make_kpi_card(
            "Movement Events Today", "0", "Buffered & flushed atomically"
        )
        self.active_time_value, self.active_time_sub = self._make_kpi_card(
            "Mouse-Active Time Today",
            "0s",
            f"State: PAUSED (threshold {self._settings.idle_threshold_seconds}s)",
        )
        self.idle_time_value, self.idle_time_sub = self._make_kpi_card(
            "Idle Time Today",
            "0s",
            "Excludes paused, sleep & locked time",
        )
        self.top_app_value, self.top_app_sub = self._make_kpi_card(
            "Most-Used App Today",
            "—",
            "Foreground: 0s  •  Mouse-active: 0s",
        )
        self.current_app_value, self.current_app_sub = self._make_kpi_card(
            "Foreground Application",
            "—",
            "Privacy-safe process tracking (no titles)",
        )

        kpi_grid.addWidget(self.distance_value.parentWidget(), 0, 0)
        kpi_grid.addWidget(self.clicks_value.parentWidget(), 0, 1)
        kpi_grid.addWidget(self.scroll_value.parentWidget(), 1, 0)
        kpi_grid.addWidget(self.moves_value.parentWidget(), 1, 1)
        kpi_grid.addWidget(self.active_time_value.parentWidget(), 2, 0)
        kpi_grid.addWidget(self.idle_time_value.parentWidget(), 2, 1)
        kpi_grid.addWidget(self.top_app_value.parentWidget(), 3, 0)
        kpi_grid.addWidget(self.current_app_value.parentWidget(), 3, 1)

        layout.addLayout(kpi_grid)

        self.dashboard_summary_label = QLabel("", page)
        self.dashboard_summary_label.setAlignment(
            Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft
        )
        self.dashboard_summary_label.setWordWrap(True)
        self.dashboard_summary_label.setObjectName("InfoCard")
        layout.addWidget(self.dashboard_summary_label, stretch=1)
        return page

    def _build_applications_page(self) -> QWidget:
        page = QWidget(self.pages)
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)

        note = QLabel(
            "Today's Application Usage (foreground time vs. mouse-active time — window titles and contents are never recorded)",
            page,
        )
        note.setObjectName("KpiSubtitle")
        note.setWordWrap(True)
        layout.addWidget(note)

        self.apps_table = QTableWidget(0, 6, page)
        self.apps_table.setObjectName("AppsTable")
        self.apps_table.setHorizontalHeaderLabels(
            [
                "Application",
                "Executable",
                "Foreground Time",
                "Mouse-Active Time",
                "Cursor Distance (px)",
                "Clicks",
            ]
        )
        self.apps_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.apps_table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.apps_table.verticalHeader().setVisible(False)
        header = self.apps_table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        for col in range(1, 6):
            header.setSectionResizeMode(col, QHeaderView.ResizeMode.ResizeToContents)

        layout.addWidget(self.apps_table, stretch=1)
        return page

    def _make_kpi_card(self, title: str, value: str, subtitle: str) -> tuple[QLabel, QLabel]:
        card = QFrame(self)
        card.setObjectName("KpiCard")
        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(16, 14, 16, 14)
        card_layout.setSpacing(6)

        title_lbl = QLabel(title, card)
        title_lbl.setObjectName("KpiTitle")
        value_lbl = QLabel(value, card)
        value_lbl.setObjectName("KpiValue")
        sub_lbl = QLabel(subtitle, card)
        sub_lbl.setObjectName("KpiSubtitle")

        card_layout.addWidget(title_lbl)
        card_layout.addWidget(value_lbl)
        card_layout.addWidget(sub_lbl)
        return value_lbl, sub_lbl

    def _make_placeholder_page(self, title: str, description: str) -> QLabel:
        card = QLabel(f"{title}\n\n{description}", self.pages)
        card.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)
        card.setWordWrap(True)
        card.setObjectName("InfoCard")
        return card

    def _on_nav_changed(self, row: int) -> None:
        if 0 <= row < self.pages.count():
            self.pages.setCurrentIndex(row)
            item = self.nav_list.item(row)
            if item is not None:
                self.header_title.setText(item.text())

    def _on_toggle_tracking(self) -> None:
        if self._tracking_service is None:
            return
        state = self._tracking_service.state
        try:
            if state == TrackingState.RUNNING:
                self._tracking_service.pause()
            elif state == TrackingState.PAUSED:
                self._tracking_service.resume()
            else:
                self._tracking_service.start()
        except Exception as exc:
            logger.exception("Tracking state transition failed: %s", exc)
        self._refresh_dashboard()

    def _on_stop_tracking(self) -> None:
        if self._tracking_service is None:
            return
        self._tracking_service.stop()
        self._refresh_dashboard()

    def _refresh_dashboard(self) -> None:
        healthy, db_msg = self._repository.check_health()

        today = date.today()
        if self._tracking_service is not None:
            today_stats = self._tracking_service.get_live_daily_stats(today)
            app_usage = self._tracking_service.get_live_application_usage(today, today)
            current_app = self._tracking_service.get_current_foreground_app()
            state = self._tracking_service.state
            activity_state = self._tracking_service.activity_state
            hook_healthy = self._tracking_service.is_backend_healthy()
            last_error = self._tracking_service.last_error
            monitors = self._tracking_service.get_monitors()
            bounds = self._tracking_service.get_virtual_bounds()
        else:
            today_stats = self._repository.get_daily_summary(today)
            app_usage = self._repository.get_application_usage(today, today)
            current_app = None
            state = TrackingState.STOPPED
            activity_state = ActivityState.PAUSED
            hook_healthy = False
            last_error = None
            monitors = []
            bounds = None

        self._update_kpis(today_stats, activity_state, app_usage, current_app)
        self._update_applications_table(app_usage)
        self._update_tracking_controls(state, hook_healthy, last_error)

        hook_label = "Active (WH_MOUSE_LL)" if hook_healthy else "Inactive"
        if last_error:
            hook_label = f"Error: {last_error}"

        if monitors and bounds is not None:
            monitor_lines = [
                f"  - {m.identifier}{' [Primary]' if m.primary_monitor else ''}: "
                f"{m.resolution_width}x{m.resolution_height} @ ({m.monitor_position_x}, {m.monitor_position_y})"
                f"{f' • {m.scale_percent}%' if m.scale_percent is not None else ''}"
                for m in monitors
            ]
            monitors_text = (
                f"{bounds.monitor_count} display(s), Virtual Desktop "
                f"{bounds.width}x{bounds.height} from ({bounds.left}, {bounds.top}) to ({bounds.right}, {bounds.bottom})\n"
                + "\n".join(monitor_lines)
            )
        else:
            monitors_text = "No monitor topology detected"

        self.dashboard_summary_label.setText(
            f"System & Engine Diagnostics ({today_stats.date.isoformat()})\n\n"
            f"• Tracking State: {state.value.upper()} ({activity_state.value.upper()})\n"
            f"• Mouse Hook: {hook_label}\n"
            f"• Database: {db_msg}\n"
            f"• Storage Path: {self._config.db_path}\n"
            f"• DPI Awareness: {self._dpi_mode}\n"
            f"• Displays: {monitors_text}\n"
            f"• Idle Threshold: {self._settings.idle_threshold_seconds}s "
            f"(Mouse-active time reflects pointer/click/scroll input, not human productivity)"
        )

        status_prefix = "DB OK" if healthy else "DB ERROR"
        display_count = len(monitors)
        self.statusBar().showMessage(
            f"{status_prefix} | Tracking: {state.value.upper()} ({activity_state.value.upper()}) "
            f"| Displays: {display_count} | DPI: {self._dpi_mode}"
        )

    def _update_kpis(
        self,
        stats: DailyStats,
        activity_state: ActivityState,
        app_usage: list[AppUsageStats],
        current_app: object | None,
    ) -> None:
        self.distance_value.setText(f"{stats.total_distance_px:,.1f} px")
        self.clicks_value.setText(f"{stats.total_clicks:,}")
        self.clicks_sub.setText(
            f"L: {stats.total_left_clicks:,}  •  "
            f"R: {stats.total_right_clicks:,}  •  "
            f"M: {stats.total_middle_clicks:,}"
        )
        self.scroll_value.setText(f"{stats.total_scroll_events:,}")
        self.scroll_sub.setText(f"Total wheel delta: {stats.total_scroll_delta:,}")
        self.moves_value.setText(f"{stats.movement_event_count:,}")
        self.active_time_value.setText(format_duration(stats.active_time_seconds))
        self.active_time_sub.setText(
            f"State: {activity_state.value.upper()} (threshold {self._settings.idle_threshold_seconds}s)"
        )
        self.idle_time_value.setText(format_duration(stats.idle_time_seconds))

        if app_usage:
            top = app_usage[0]
            self.top_app_value.setText(top.application_name)
            self.top_app_sub.setText(
                f"Foreground: {format_duration(top.foreground_duration_seconds)}  •  "
                f"Mouse-active: {format_duration(top.active_mouse_duration_seconds)}"
            )
        else:
            self.top_app_value.setText("—")
            self.top_app_sub.setText("Foreground: 0s  •  Mouse-active: 0s")

        if current_app is not None:
            exe = current_app.executable_name or "system"
            self.current_app_value.setText(current_app.application_name)
            self.current_app_sub.setText(f"Process: {exe} (PID {current_app.process_identifier})")
        else:
            self.current_app_value.setText("—")
            self.current_app_sub.setText("Privacy-safe process tracking (no titles)")

    def _update_applications_table(self, app_usage: list[AppUsageStats]) -> None:
        self.apps_table.setRowCount(len(app_usage))
        for row_idx, app in enumerate(app_usage):
            values = (
                app.application_name,
                app.executable_name or "—",
                format_duration(app.foreground_duration_seconds),
                format_duration(app.active_mouse_duration_seconds),
                f"{app.distance_px:,.1f}",
                f"{app.click_count:,}",
            )
            for col_idx, val in enumerate(values):
                item = QTableWidgetItem(val)
                if col_idx >= 2:
                    item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                self.apps_table.setItem(row_idx, col_idx, item)

    def _update_tracking_controls(
        self,
        state: TrackingState,
        hook_healthy: bool,
        last_error: str | None,
    ) -> None:
        has_service = self._tracking_service is not None
        self.toggle_tracking_button.setEnabled(has_service)
        self.stop_tracking_button.setEnabled(has_service and state != TrackingState.STOPPED)

        if last_error:
            self.tracking_pill.setText("Error")
            self.tracking_pill.setProperty("state", "error")
        elif state == TrackingState.RUNNING:
            self.tracking_pill.setText("Tracking Active" if hook_healthy else "Starting...")
            self.tracking_pill.setProperty("state", "running")
            self.toggle_tracking_button.setText("Pause Tracking")
        elif state == TrackingState.PAUSED:
            self.tracking_pill.setText("Paused")
            self.tracking_pill.setProperty("state", "paused")
            self.toggle_tracking_button.setText("Resume Tracking")
        else:
            self.tracking_pill.setText("Stopped")
            self.tracking_pill.setProperty("state", "stopped")
            self.toggle_tracking_button.setText("Start Tracking")

        self.tracking_pill.style().unpolish(self.tracking_pill)
        self.tracking_pill.style().polish(self.tracking_pill)

    def closeEvent(self, event: QCloseEvent) -> None:
        self._refresh_timer.stop()
        if self._tracking_service is not None:
            self._tracking_service.stop()
        super().closeEvent(event)

    def _apply_styles(self) -> None:
        self.setStyleSheet(
            """
            QMainWindow {
                background-color: #0f172a;
                color: #e2e8f0;
            }
            #Sidebar {
                background-color: #111827;
                border-right: 1px solid #1f2937;
            }
            #BrandTitle {
                font-size: 20px;
                font-weight: 700;
                color: #f8fafc;
            }
            #BrandSubtitle {
                font-size: 12px;
                color: #94a3b8;
                margin-bottom: 6px;
            }
            #NavList {
                background-color: transparent;
                border: none;
                outline: none;
                color: #cbd5e1;
                font-size: 14px;
            }
            #NavList::item {
                padding: 10px 12px;
                border-radius: 6px;
                margin-bottom: 4px;
            }
            #NavList::item:selected {
                background-color: #2563eb;
                color: #ffffff;
                font-weight: 600;
            }
            #NavList::item:hover:!selected {
                background-color: #1e293b;
            }
            #PrivacyBadge {
                background-color: #1e293b;
                border: 1px solid #334155;
                border-radius: 8px;
                padding: 10px;
                color: #94a3b8;
                font-size: 11px;
                line-height: 1.4;
            }
            #HeaderCard {
                background-color: #1e293b;
                border: 1px solid #334155;
                border-radius: 10px;
            }
            #PageTitle {
                font-size: 18px;
                font-weight: 600;
                color: #f8fafc;
            }
            #StatusPill {
                background-color: #334155;
                color: #f8fafc;
                padding: 5px 12px;
                border-radius: 12px;
                font-size: 12px;
                font-weight: 600;
            }
            #StatusPill[state="running"] {
                background-color: #15803d;
                color: #f0fdf4;
            }
            #StatusPill[state="paused"] {
                background-color: #b45309;
                color: #fffbeb;
            }
            #StatusPill[state="error"] {
                background-color: #b91c1c;
                color: #fef2f2;
            }
            #PrimaryButton {
                background-color: #2563eb;
                color: #ffffff;
                border: none;
                border-radius: 6px;
                padding: 6px 14px;
                font-weight: 600;
            }
            #PrimaryButton:hover {
                background-color: #1d4ed8;
            }
            #PrimaryButton:disabled {
                background-color: #334155;
                color: #64748b;
            }
            #SecondaryButton {
                background-color: #334155;
                color: #e2e8f0;
                border: 1px solid #475569;
                border-radius: 6px;
                padding: 6px 12px;
                font-weight: 500;
            }
            #SecondaryButton:hover {
                background-color: #475569;
            }
            #SecondaryButton:disabled {
                color: #64748b;
                border-color: #334155;
            }
            #KpiCard {
                background-color: #1e293b;
                border: 1px solid #334155;
                border-radius: 10px;
            }
            #KpiTitle {
                font-size: 12px;
                font-weight: 600;
                color: #94a3b8;
            }
            #KpiValue {
                font-size: 26px;
                font-weight: 700;
                color: #f8fafc;
            }
            #KpiSubtitle {
                font-size: 12px;
                color: #94a3b8;
            }
            #InfoCard {
                background-color: #1e293b;
                border: 1px solid #334155;
                border-radius: 10px;
                padding: 20px;
                font-size: 14px;
                color: #e2e8f0;
            }
            #AppsTable {
                background-color: #1e293b;
                border: 1px solid #334155;
                border-radius: 10px;
                gridline-color: #334155;
                color: #e2e8f0;
                font-size: 13px;
            }
            #AppsTable QHeaderView::section {
                background-color: #111827;
                color: #94a3b8;
                border: none;
                border-bottom: 1px solid #334155;
                padding: 8px 10px;
                font-weight: 600;
            }
            QStatusBar {
                background-color: #111827;
                color: #94a3b8;
                border-top: 1px solid #1f2937;
            }
            """
        )
