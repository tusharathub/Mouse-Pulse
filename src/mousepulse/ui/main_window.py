"""PySide6 main window shell, responsive dashboard, and background lifecycle for MousePulse."""

from __future__ import annotations

import logging
import time
from datetime import date

import pyqtgraph as pg
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QCloseEvent, QHideEvent, QResizeEvent, QShowEvent
from PySide6.QtWidgets import (
    QApplication,
    QFrame,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QPushButton,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from mousepulse.config import AppConfig, UserSettings
from mousepulse.core.analytics import fill_missing_hours, format_duration
from mousepulse.core.models import (
    ActivityState,
    AppUsageStats,
    DailyStats,
    HourlyStats,
    TrackingState,
)
from mousepulse.core.service import TrackingService
from mousepulse.storage.repository import StatsRepository
from mousepulse.ui.pages import AppsPage, ChartsPage, HistoryPage, SettingsPage
from mousepulse.ui.theme import ACCENT_PRIMARY, APP_STYLESHEET, style_plot_widget
from mousepulse.ui.tray import MousePulseTrayController, create_app_icon
from mousepulse.ui.widgets import (
    AppShareRow,
    KpiCard,
    ResponsiveCardGrid,
    ResponsiveSplitPanel,
    wrap_in_scroll_area,
)

logger = logging.getLogger("mousepulse.ui.main_window")


class MainWindow(QMainWindow):
    """Primary responsive desktop window hosting navigation, live controls, and analytics."""

    def __init__(
        self,
        config: AppConfig,
        settings: UserSettings,
        repository: StatsRepository,
        dpi_mode: str,
        tracking_service: TrackingService | None = None,
        *,
        enable_tray: bool = True,
    ) -> None:
        super().__init__()
        self._config = config
        self._settings = settings
        self._repository = repository
        self._dpi_mode = dpi_mode
        self._tracking_service = tracking_service
        self._last_heavy_refresh_mono = 0.0
        self._last_health_check_mono = 0.0
        self._cached_db_health: tuple[bool, str] = (True, "SQLite WAL (ok)")
        self._last_top_apps_sig: tuple[tuple[str, str, int], ...] = ()
        self._force_quit = False
        self._cleaned_up = False

        self.setWindowTitle(f"{config.app_name} v{config.version}")
        self.setWindowIcon(create_app_icon(TrackingState.RUNNING))
        self.resize(1160, 760)
        self.setMinimumSize(720, 500)

        self._build_ui()

        self.tray_controller: MousePulseTrayController | None = None
        if enable_tray:
            self.tray_controller = MousePulseTrayController(
                tracking_service=self._tracking_service,
                on_open=self.restore_from_tray,
                on_toggle_tracking=self._on_toggle_tracking,
                on_stop_tracking=self._on_stop_tracking,
                on_quit=self.request_quit,
                parent=self,
            )
            self.tray_controller.show()

        self._refresh_timer = QTimer(self)
        self._refresh_timer.setInterval(250)
        self._refresh_timer.timeout.connect(self._on_tick_refresh)
        self._refresh_timer.start()

        if self._tracking_service is not None and self._settings.auto_start_tracking:
            try:
                self._tracking_service.start()
            except Exception as exc:
                logger.warning("Auto-start tracking failed: %s", exc)

        self._refresh_all(force_active_page=True)

    def _build_ui(self) -> None:
        root = QWidget(self)
        root_layout = QHBoxLayout(root)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        # Left navigation rail
        self._sidebar = QFrame(root)
        self._sidebar.setObjectName("Sidebar")
        self._sidebar.setFixedWidth(212)
        sidebar_layout = QVBoxLayout(self._sidebar)
        sidebar_layout.setContentsMargins(14, 18, 14, 14)
        sidebar_layout.setSpacing(10)

        brand_row = QHBoxLayout()
        brand_row.setSpacing(6)
        brand = QLabel("MousePulse", self._sidebar)
        brand.setObjectName("BrandTitle")
        brand_row.addWidget(brand)
        ver = QLabel(f"v{self._config.version}", self._sidebar)
        ver.setObjectName("BrandVersion")
        ver.setAlignment(Qt.AlignmentFlag.AlignBottom | Qt.AlignmentFlag.AlignLeft)
        brand_row.addWidget(ver)
        brand_row.addStretch(1)
        sidebar_layout.addLayout(brand_row)

        self.nav_list = QListWidget(self._sidebar)
        self.nav_list.setObjectName("NavList")
        self.nav_list.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        for label in ("Dashboard", "Activity Charts", "Applications", "History", "Settings"):
            self.nav_list.addItem(QListWidgetItem(label))
        self.nav_list.setCurrentRow(0)
        sidebar_layout.addWidget(self.nav_list, stretch=1)

        privacy_footer = QLabel(
            "100% Local • Private\nNo keystrokes or window titles",
            self._sidebar,
        )
        privacy_footer.setObjectName("PrivacyFooter")
        privacy_footer.setWordWrap(True)
        sidebar_layout.addWidget(privacy_footer)

        # Right workspace column
        workspace = QWidget(root)
        workspace_layout = QVBoxLayout(workspace)
        workspace_layout.setContentsMargins(0, 0, 0, 0)
        workspace_layout.setSpacing(0)

        header = QFrame(workspace)
        header.setObjectName("TopHeader")
        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(22, 14, 22, 14)
        header_layout.setSpacing(10)

        title_col = QVBoxLayout()
        title_col.setContentsMargins(0, 0, 0, 0)
        title_col.setSpacing(2)
        self.header_title = QLabel("Dashboard", header)
        self.header_title.setObjectName("PageTitle")
        self.header_subtitle = QLabel(date.today().strftime("%A, %b %d, %Y"), header)
        self.header_subtitle.setObjectName("PageSubtitle")
        title_col.addWidget(self.header_title)
        title_col.addWidget(self.header_subtitle)
        header_layout.addLayout(title_col)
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

        workspace_layout.addWidget(header)

        # Scrollable page stack so resizing never clips content
        self.pages = QStackedWidget(workspace)
        self.dashboard_page = self._build_dashboard_page()
        self.charts_page = ChartsPage(self._repository, self._tracking_service)
        self.apps_page = AppsPage(self._repository, self._tracking_service)
        self.history_page = HistoryPage(self._repository, self._tracking_service)
        self.settings_page = SettingsPage(
            config=self._config,
            settings=self._settings,
            repository=self._repository,
            tracking_service=self._tracking_service,
            on_data_changed=lambda: self._refresh_all(force_active_page=True),
        )

        self.pages.addWidget(wrap_in_scroll_area(self.dashboard_page, self.pages))
        self.pages.addWidget(wrap_in_scroll_area(self.charts_page, self.pages))
        self.pages.addWidget(wrap_in_scroll_area(self.apps_page, self.pages))
        self.pages.addWidget(wrap_in_scroll_area(self.history_page, self.pages))
        self.pages.addWidget(wrap_in_scroll_area(self.settings_page, self.pages))

        for subpage in (self.charts_page, self.apps_page, self.history_page, self.settings_page):
            if subpage.layout() is not None:
                subpage.layout().setContentsMargins(22, 18, 22, 18)

        workspace_layout.addWidget(self.pages, stretch=1)

        root_layout.addWidget(self._sidebar)
        root_layout.addWidget(workspace, stretch=1)
        self.setCentralWidget(root)

        self.nav_list.currentRowChanged.connect(self._on_nav_changed)
        self.setStyleSheet(APP_STYLESHEET)

    def _build_dashboard_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(22, 18, 22, 18)
        layout.setSpacing(14)

        self.distance_card = KpiCard(
            "Cursor Distance", "0.0 px", "0 moves • Virtual desktop"
        )
        self.clicks_card = KpiCard(
            "Total Clicks", "0", "0 L • 0 R • 0 M | 0 scrolls"
        )
        self.active_card = KpiCard(
            "Mouse-Active Time", "0s", f"Paused • {self._settings.idle_threshold_seconds}s threshold"
        )
        self.idle_card = KpiCard(
            "Idle Time", "0s", "Excludes sleep & lock"
        )

        # Keep direct label attributes for clarity and test compatibility.
        self.distance_value = self.distance_card.value_label
        self.distance_sub = self.distance_card.subtitle_label
        self.clicks_value = self.clicks_card.value_label
        self.clicks_sub = self.clicks_card.subtitle_label
        self.active_time_value = self.active_card.value_label
        self.active_time_sub = self.active_card.subtitle_label
        self.idle_time_value = self.idle_card.value_label
        self.idle_time_sub = self.idle_card.subtitle_label

        self.kpi_grid = ResponsiveCardGrid(
            [self.distance_card, self.clicks_card, self.active_card, self.idle_card],
            page,
        )
        layout.addWidget(self.kpi_grid)

        # Left Bento panel: Today's hourly pulse chart
        pulse_card = QFrame(page)
        pulse_card.setObjectName("SurfaceCard")
        pulse_layout = QVBoxLayout(pulse_card)
        pulse_layout.setContentsMargins(16, 14, 16, 14)
        pulse_layout.setSpacing(8)

        pulse_header = QHBoxLayout()
        pulse_title = QLabel("Today's Hourly Pulse (px)", pulse_card)
        pulse_title.setObjectName("SectionTitle")
        pulse_header.addWidget(pulse_title)
        pulse_header.addStretch(1)
        self.pulse_peak_label = QLabel("", pulse_card)
        self.pulse_peak_label.setObjectName("KpiSubtitle")
        pulse_header.addWidget(self.pulse_peak_label)
        pulse_layout.addLayout(pulse_header)

        self.dashboard_hourly_plot = pg.PlotWidget(pulse_card)
        style_plot_widget(self.dashboard_hourly_plot, "Pixels")
        self.dashboard_hourly_plot.setMinimumHeight(230)
        self.dashboard_hourly_plot.getAxis("bottom").setTicks(
            [[(h, f"{h:02d}") for h in range(0, 24, 3)]]
        )
        pulse_layout.addWidget(self.dashboard_hourly_plot, stretch=1)

        # Right Bento panel: Top applications today
        apps_card = QFrame(page)
        apps_card.setObjectName("SurfaceCard")
        apps_layout = QVBoxLayout(apps_card)
        apps_layout.setContentsMargins(16, 14, 16, 14)
        apps_layout.setSpacing(8)

        apps_header = QHBoxLayout()
        apps_title = QLabel("Top Applications Today", apps_card)
        apps_title.setObjectName("SectionTitle")
        apps_header.addWidget(apps_title)
        apps_header.addStretch(1)

        self.now_app_label = QLabel("Now: —", apps_card)
        self.now_app_label.setObjectName("KpiSubtitle")
        apps_header.addWidget(self.now_app_label)
        apps_layout.addLayout(apps_header)

        self.top_apps_container = QWidget(apps_card)
        self.top_apps_layout = QVBoxLayout(self.top_apps_container)
        self.top_apps_layout.setContentsMargins(0, 4, 0, 4)
        self.top_apps_layout.setSpacing(6)
        apps_layout.addWidget(self.top_apps_container, stretch=1)

        apps_footer = QHBoxLayout()
        apps_footer.addStretch(1)
        view_apps_btn = QPushButton("View All Applications", apps_card)
        view_apps_btn.setObjectName("SecondaryButton")
        view_apps_btn.clicked.connect(lambda: self.nav_list.setCurrentRow(2))
        apps_footer.addWidget(view_apps_btn)
        apps_layout.addLayout(apps_footer)

        self.bento_split = ResponsiveSplitPanel(pulse_card, apps_card, breakpoint=720, parent=page)
        layout.addWidget(self.bento_split, stretch=1)

        # Compact bottom system strip (replaces verbose debug dump)
        strip = QFrame(page)
        strip.setObjectName("SystemStrip")
        strip_layout = QHBoxLayout(strip)
        strip_layout.setContentsMargins(14, 9, 14, 9)
        self.system_strip_label = QLabel("", strip)
        self.system_strip_label.setObjectName("SystemStripText")
        self.system_strip_label.setWordWrap(True)
        strip_layout.addWidget(self.system_strip_label, stretch=1)
        layout.addWidget(strip)

        return page

    def resizeEvent(self, event: QResizeEvent) -> None:
        super().resizeEvent(event)
        target_sidebar = 180 if event.size().width() < 860 else 212
        if self._sidebar.width() != target_sidebar:
            self._sidebar.setFixedWidth(target_sidebar)

    def _on_nav_changed(self, row: int) -> None:
        if 0 <= row < self.pages.count():
            self.pages.setCurrentIndex(row)
            item = self.nav_list.item(row)
            if item is not None:
                self.header_title.setText(item.text())
            self._refresh_active_page()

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
        self._refresh_all(force_active_page=True)

    def _on_stop_tracking(self) -> None:
        if self._tracking_service is None:
            return
        self._tracking_service.stop()
        self._refresh_all(force_active_page=True)

    def _on_tick_refresh(self) -> None:
        self._refresh_all(force_active_page=False)

    def _refresh_active_page(self) -> None:
        idx = self.pages.currentIndex()
        if idx == 0:
            self._refresh_dashboard_chart(date.today())
        elif idx == 1:
            self.charts_page.refresh()
        elif idx == 2:
            self.apps_page.refresh()
        elif idx == 3:
            self.history_page.refresh()
        self._last_heavy_refresh_mono = time.monotonic()

    def _refresh_all(self, *, force_active_page: bool) -> None:
        now_mono = time.monotonic()
        if force_active_page or (now_mono - self._last_health_check_mono >= 30.0):
            self._cached_db_health = self._repository.check_health()
            self._last_health_check_mono = now_mono
        healthy, db_msg = self._cached_db_health

        today = date.today()
        self.header_subtitle.setText(today.strftime("%A, %b %d, %Y"))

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

        self._update_kpis(today_stats, activity_state)
        self._update_top_apps(app_usage, current_app)
        self._update_tracking_controls(state, hook_healthy, last_error)
        if self.tray_controller is not None:
            self.tray_controller.refresh()

        if force_active_page or (now_mono - self._last_heavy_refresh_mono >= 2.0):
            self._refresh_active_page()

        if monitors and bounds is not None:
            primary = next((m for m in monitors if m.primary_monitor), monitors[0])
            scale_str = f" @ {primary.scale_percent}%" if primary.scale_percent else ""
            display_summary = f"{bounds.monitor_count} display(s) ({bounds.width}x{bounds.height}{scale_str})"
        else:
            display_summary = "No displays detected"

        self.system_strip_label.setText(
            f"Displays: {display_summary}  •  DPI: {self._dpi_mode}  •  "
            f"Storage: {db_msg}  •  Mouse-active time reflects pointer input, not productivity."
        )

        status_prefix = "DB OK" if healthy else "DB ERROR"
        self.statusBar().showMessage(
            f"{status_prefix} | {state.value.upper()} ({activity_state.value.upper()}) "
            f"| Displays: {len(monitors)} | DPI: {self._dpi_mode}"
        )

    def _update_kpis(self, stats: DailyStats, activity_state: ActivityState) -> None:
        self.distance_value.setText(f"{stats.total_distance_px:,.1f} px")
        self.distance_sub.setText(f"{stats.movement_event_count:,} moves • Virtual desktop")

        self.clicks_value.setText(f"{stats.total_clicks:,}")
        self.clicks_sub.setText(
            f"{stats.total_left_clicks:,} L • {stats.total_right_clicks:,} R • "
            f"{stats.total_middle_clicks:,} M  |  {stats.total_scroll_events:,} scrolls"
        )

        self.active_time_value.setText(format_duration(stats.active_time_seconds))
        self.active_time_sub.setText(
            f"{activity_state.value.capitalize()} • {self._settings.idle_threshold_seconds}s threshold"
        )

        self.idle_time_value.setText(format_duration(stats.idle_time_seconds))
        total_tracked = stats.active_time_seconds + stats.idle_time_seconds
        if total_tracked > 0:
            pct = int(round((stats.active_time_seconds / total_tracked) * 100))
            self.idle_time_sub.setText(f"Active ratio {pct}% • Excludes sleep & lock")
        else:
            self.idle_time_sub.setText("Excludes paused, sleep & lock")

    def _refresh_dashboard_chart(self, today: date) -> None:
        if self._tracking_service is not None:
            raw_hourly = self._tracking_service.get_live_hourly_stats(today)
        else:
            raw_hourly = self._repository.get_hourly_stats(today)

        hourly: list[HourlyStats] = fill_missing_hours(raw_hourly, today)
        xs = [h.hour for h in hourly]
        ys = [h.distance_px for h in hourly]

        self.dashboard_hourly_plot.clear()
        bars = pg.BarGraphItem(x=xs, height=ys, width=0.6, brush=ACCENT_PRIMARY, pen=None)
        self.dashboard_hourly_plot.addItem(bars)
        self.dashboard_hourly_plot.setXRange(-0.7, 23.7, padding=0)
        peak_val = max(ys, default=0.0)
        self.dashboard_hourly_plot.setYRange(0, max(peak_val * 1.15, 10.0), padding=0)

        if peak_val > 0:
            peak_hour = max(hourly, key=lambda h: h.distance_px).hour
            self.pulse_peak_label.setText(f"Peak {peak_hour:02d}:00 ({peak_val:,.0f} px)")
        else:
            self.pulse_peak_label.setText("No activity yet today")

    def _update_top_apps(
        self,
        app_usage: list[AppUsageStats],
        current_app: object | None,
    ) -> None:
        if current_app is not None:
            self.now_app_label.setText(f"Now: {current_app.application_name}")
        else:
            self.now_app_label.setText("Now: —")

        top_five = app_usage[:5]
        max_fg = max((a.foreground_duration_seconds for a in top_five), default=0.0)
        sig = tuple(
            (
                a.application_name,
                (
                    f"{format_duration(a.foreground_duration_seconds)} • "
                    f"{int(round((a.active_mouse_duration_seconds / a.foreground_duration_seconds) * 100)) if a.foreground_duration_seconds > 0 else 0}% active"
                ),
                int(round((a.foreground_duration_seconds / max_fg) * 100)) if max_fg > 0 else 0,
            )
            for a in top_five
        )
        if sig == self._last_top_apps_sig:
            return
        self._last_top_apps_sig = sig

        while self.top_apps_layout.count():
            item = self.top_apps_layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()

        if not sig:
            empty_lbl = QLabel(
                "Switch between apps while tracking to see foreground vs. mouse-active time here.",
                self.top_apps_container,
            )
            empty_lbl.setObjectName("KpiSubtitle")
            empty_lbl.setWordWrap(True)
            self.top_apps_layout.addWidget(empty_lbl)
            self.top_apps_layout.addStretch(1)
            return

        for name, dur_text, pct in sig:
            self.top_apps_layout.addWidget(
                AppShareRow(name, dur_text, pct, parent=self.top_apps_container)
            )
        self.top_apps_layout.addStretch(1)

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

    def restore_from_tray(self) -> None:
        """Restore and raise the main window from the system tray."""
        self.showNormal()
        self.activateWindow()
        self.raise_()
        self._refresh_all(force_active_page=True)
        if not self._refresh_timer.isActive():
            self._refresh_timer.start()

    def shutdown_cleanly(self) -> None:
        """Stop timers, hide tray icon, and flush/stop the tracking service once."""
        if self._cleaned_up:
            return
        self._cleaned_up = True
        self._refresh_timer.stop()
        if self.tray_controller is not None:
            self.tray_controller.hide()
        if self._tracking_service is not None:
            self._tracking_service.stop()

    def request_quit(self) -> None:
        """Quit the entire application cleanly from the tray menu or exit action."""
        self._force_quit = True
        self.shutdown_cleanly()
        self.close()
        app = QApplication.instance()
        if app is not None:
            app.quit()

    def hideEvent(self, event: QHideEvent) -> None:
        self._refresh_timer.stop()
        super().hideEvent(event)

    def showEvent(self, event: QShowEvent) -> None:
        super().showEvent(event)
        if not self._refresh_timer.isActive():
            self._refresh_timer.start()
        self._refresh_all(force_active_page=True)

    def closeEvent(self, event: QCloseEvent) -> None:
        if (
            not self._force_quit
            and self.tray_controller is not None
            and self.tray_controller.is_available
        ):
            event.ignore()
            self.hide()
            self.tray_controller.notify_minimized_once()
            return

        self.shutdown_cleanly()
        super().closeEvent(event)
