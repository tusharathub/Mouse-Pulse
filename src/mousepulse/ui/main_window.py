"""PySide6 main window shell, broadsheet editorial UI, and background lifecycle."""

from __future__ import annotations

import logging
import time
from datetime import date

import pyqtgraph as pg
from PySide6.QtCore import QEasingCurve, QPropertyAnimation, Qt, QTimer
from PySide6.QtGui import QCloseEvent, QHideEvent, QResizeEvent, QShowEvent
from PySide6.QtWidgets import (
    QApplication,
    QFrame,
    QGraphicsOpacityEffect,
    QHBoxLayout,
    QLabel,
    QListView,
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
from mousepulse.ui.theme import ACCENT_TERRACOTTA, APP_STYLESHEET, style_plot_widget
from mousepulse.ui.tray import MousePulseTrayController, create_app_icon
from mousepulse.ui.widgets import (
    ActivityBalanceBar,
    AppShareRow,
    CrosshairDivider,
    KpiCard,
    ResponsiveCardGrid,
    ResponsiveSplitPanel,
    wrap_in_scroll_area,
)

logger = logging.getLogger("mousepulse.ui.main_window")

_NAV_ITEMS: tuple[tuple[str, str], ...] = (
    ("01  DASHBOARD", "Dashboard"),
    ("02  CHARTS", "Activity Charts"),
    ("03  APPLICATIONS", "Applications"),
    ("04  HISTORY", "History"),
    ("05  SETTINGS", "Settings"),
)


class MainWindow(QMainWindow):
    """Primary responsive desktop window hosting top tab navigation, live dock, and analytics."""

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
        self._page_fade_anim: QPropertyAnimation | None = None
        self._force_quit = False
        self._cleaned_up = False

        self.setWindowTitle(f"{config.app_name} v{config.version}")
        self.setWindowIcon(create_app_icon(TrackingState.RUNNING))
        self.resize(1160, 780)
        self.setMinimumSize(680, 500)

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

        # 1. Left Broadsheet Charcoal Sidebar (matches website MotionLab dark column)
        self._sidebar = QFrame(root)
        self._sidebar.setObjectName("StudioSidebar")
        self._sidebar.setFixedWidth(224)
        side_layout = QVBoxLayout(self._sidebar)
        side_layout.setContentsMargins(16, 18, 16, 16)
        side_layout.setSpacing(14)

        brand_row = QHBoxLayout()
        brand_row.setContentsMargins(0, 0, 0, 0)
        brand_row.setSpacing(10)

        monogram = QLabel("MP", self._sidebar)
        monogram.setObjectName("SidebarMonogram")
        monogram.setFixedSize(30, 30)
        monogram.setAlignment(Qt.AlignmentFlag.AlignCenter)
        brand_row.addWidget(monogram)

        brand_col = QVBoxLayout()
        brand_col.setContentsMargins(0, 0, 0, 0)
        brand_col.setSpacing(1)
        brand_title = QLabel("MousePulse", self._sidebar)
        brand_title.setObjectName("SidebarBrandTitle")
        brand_sub = QLabel(f"EDITION 01 • V{self._config.version}", self._sidebar)
        brand_sub.setObjectName("SidebarBrandSub")
        brand_col.addWidget(brand_title)
        brand_col.addWidget(brand_sub)
        brand_row.addLayout(brand_col, stretch=1)
        side_layout.addLayout(brand_row)

        top_rule = QFrame(self._sidebar)
        top_rule.setObjectName("SidebarRule")
        top_rule.setFrameShape(QFrame.Shape.HLine)
        side_layout.addWidget(top_rule)

        self._top_nav_bar = QFrame(self._sidebar)
        self._top_nav_bar.setObjectName("TopNavBar")
        nav_wrap = QVBoxLayout(self._top_nav_bar)
        nav_wrap.setContentsMargins(0, 0, 0, 0)
        nav_wrap.setSpacing(0)

        self.nav_list = QListWidget(self._top_nav_bar)
        self.nav_list.setObjectName("TopNavList")
        self.nav_list.setFlow(QListView.Flow.TopToBottom)
        self.nav_list.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.nav_list.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.nav_list.setFixedHeight(255)
        for tab_slug, full_title in _NAV_ITEMS:
            item = QListWidgetItem(tab_slug)
            item.setData(Qt.ItemDataRole.UserRole, full_title)
            self.nav_list.addItem(item)
        self.nav_list.setCurrentRow(0)
        nav_wrap.addWidget(self.nav_list)
        side_layout.addWidget(self._top_nav_bar)

        side_layout.addStretch(1)

        # Live Sidebar Ledger & Tracking Controls
        self.mint_dock = QFrame(self._sidebar)
        self.mint_dock.setObjectName("SidebarLedgerBox")
        dock_layout = QVBoxLayout(self.mint_dock)
        dock_layout.setContentsMargins(12, 12, 12, 12)
        dock_layout.setSpacing(8)

        self.tracking_pill = QLabel("● STOPPED", self.mint_dock)
        self.tracking_pill.setObjectName("DockStateText")
        dock_layout.addWidget(self.tracking_pill)

        self.dock_telemetry = QLabel("0 px • 0 clicks", self.mint_dock)
        self.dock_telemetry.setObjectName("DockTelemetryText")
        self.dock_telemetry.setWordWrap(True)
        dock_layout.addWidget(self.dock_telemetry)

        self.toggle_tracking_button = QPushButton("Start Tracking", self.mint_dock)
        self.toggle_tracking_button.setObjectName("DockPrimaryButton")
        self.toggle_tracking_button.clicked.connect(self._on_toggle_tracking)
        dock_layout.addWidget(self.toggle_tracking_button)

        self.stop_tracking_button = QPushButton("Stop", self.mint_dock)
        self.stop_tracking_button.setObjectName("DockSecondaryButton")
        self.stop_tracking_button.clicked.connect(self._on_stop_tracking)
        dock_layout.addWidget(self.stop_tracking_button)

        side_layout.addWidget(self.mint_dock)
        root_layout.addWidget(self._sidebar)

        # 2. Right Warm Ivory Editorial Workspace
        workspace = QWidget(root)
        workspace_layout = QVBoxLayout(workspace)
        workspace_layout.setContentsMargins(0, 0, 0, 0)
        workspace_layout.setSpacing(0)

        hero_wrap = QWidget(workspace)
        hero_layout = QVBoxLayout(hero_wrap)
        hero_layout.setContentsMargins(24, 16, 24, 6)
        hero_layout.setSpacing(6)

        meta_row = QHBoxLayout()
        meta_row.setContentsMargins(0, 0, 0, 0)
        self.header_subtitle = QLabel(date.today().strftime("%A, %b %d, %Y"), hero_wrap)
        self.header_subtitle.setObjectName("PageSubtitle")
        meta_row.addWidget(self.header_subtitle)
        meta_row.addStretch(1)
        self.privacy_tag = QLabel("LOCAL-FIRST • ZERO KEYLOGS", hero_wrap)
        self.privacy_tag.setObjectName("PrivacyMonoTag")
        meta_row.addWidget(self.privacy_tag)
        hero_layout.addLayout(meta_row)

        self.header_title = QLabel("Dashboard", hero_wrap)
        self.header_title.setObjectName("PageTitle")
        hero_layout.addWidget(self.header_title)
        hero_layout.addWidget(CrosshairDivider(hero_wrap))
        workspace_layout.addWidget(hero_wrap)

        # Scrollable Page Stack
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
                subpage.layout().setContentsMargins(24, 10, 24, 16)

        workspace_layout.addWidget(self.pages, stretch=1)
        root_layout.addWidget(workspace, stretch=1)

        self.setCentralWidget(root)

        self.nav_list.currentRowChanged.connect(self._on_nav_changed)
        self.setStyleSheet(APP_STYLESHEET)

    def _build_dashboard_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(24, 10, 24, 14)
        layout.setSpacing(14)

        self.distance_card = KpiCard(
            "CURSOR DISTANCE",
            "0.0 px",
            "0 moves • Virtual desktop",
            accent="mint",
        )
        self.clicks_card = KpiCard(
            "TOTAL CLICKS",
            "0",
            "0 L • 0 R • 0 M  |  0 scrolls",
        )
        self.active_card = KpiCard(
            "ACTIVE MOUSE",
            "0s",
            f"Paused • {self._settings.idle_threshold_seconds}s threshold",
        )
        self.idle_card = KpiCard(
            "AWAKE IDLE",
            "0s",
            "Excludes sleep & lock",
        )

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
        self.dashboard_hourly_plot.setMinimumHeight(210)
        self.dashboard_hourly_plot.getAxis("bottom").setTicks(
            [[(h, f"{h:02d}") for h in range(0, 24, 3)]]
        )
        pulse_layout.addWidget(self.dashboard_hourly_plot, stretch=1)

        balance_header = QHBoxLayout()
        balance_header.setContentsMargins(0, 4, 0, 0)
        balance_title = QLabel("ACTIVE VS. AWAKE-IDLE RATIO", pulse_card)
        balance_title.setObjectName("KpiTitle")
        self.balance_summary_label = QLabel("0s active • 0s idle", pulse_card)
        self.balance_summary_label.setObjectName("PageSubtitle")
        balance_header.addWidget(balance_title)
        balance_header.addStretch(1)
        balance_header.addWidget(self.balance_summary_label)
        pulse_layout.addLayout(balance_header)

        self.activity_balance_bar = ActivityBalanceBar(pulse_card)
        pulse_layout.addWidget(self.activity_balance_bar)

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

        self.bento_split = ResponsiveSplitPanel(pulse_card, apps_card, breakpoint=700, parent=page)
        layout.addWidget(self.bento_split, stretch=1)

        # Compact system telemetry strip
        strip = QFrame(page)
        strip.setObjectName("SystemStrip")
        strip_layout = QHBoxLayout(strip)
        strip_layout.setContentsMargins(14, 8, 14, 8)
        self.system_strip_label = QLabel("", strip)
        self.system_strip_label.setObjectName("SystemStripText")
        self.system_strip_label.setWordWrap(True)
        strip_layout.addWidget(self.system_strip_label, stretch=1)
        layout.addWidget(strip)

        return page

    def resizeEvent(self, event: QResizeEvent) -> None:
        super().resizeEvent(event)
        w = event.size().width()
        self._sidebar.setFixedWidth(224 if w >= 840 else 188)
        self.privacy_tag.setVisible(w >= 840)
        self.dock_telemetry.setVisible(w >= 820)

    def _on_nav_changed(self, row: int) -> None:
        if 0 <= row < self.pages.count():
            self.pages.setCurrentIndex(row)
            item = self.nav_list.item(row)
            if item is not None:
                title = item.data(Qt.ItemDataRole.UserRole) or item.text()
                self.header_title.setText(str(title))
            self._animate_page_entrance(self.pages.currentWidget())
            self._refresh_active_page()

    def _animate_page_entrance(self, page_widget: QWidget | None) -> None:
        if page_widget is None or not self.isVisible():
            return
        if self._page_fade_anim is not None:
            self._page_fade_anim.stop()
        effect = QGraphicsOpacityEffect(page_widget)
        effect.setOpacity(0.55)
        page_widget.setGraphicsEffect(effect)
        anim = QPropertyAnimation(effect, b"opacity", page_widget)
        anim.setDuration(140)
        anim.setStartValue(0.55)
        anim.setEndValue(1.0)
        anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        anim.finished.connect(lambda: page_widget.setGraphicsEffect(None))
        self._page_fade_anim = anim
        anim.start()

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
        self._update_tracking_controls(state, hook_healthy, last_error, today_stats)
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
            f"DISPLAYS: {display_summary}  •  DPI: {self._dpi_mode.upper()}  •  "
            f"STORAGE: {db_msg.upper()}  •  Mouse-active measures input, not productivity"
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
        self.activity_balance_bar.set_ratio(stats.active_time_seconds, stats.idle_time_seconds)
        total_tracked = stats.active_time_seconds + stats.idle_time_seconds
        if total_tracked > 0:
            pct = int(round((stats.active_time_seconds / total_tracked) * 100))
            self.idle_time_sub.setText(f"Active ratio {pct}% • Excludes sleep & lock")
            self.balance_summary_label.setText(
                f"{format_duration(stats.active_time_seconds)} active ({pct}%) • "
                f"{format_duration(stats.idle_time_seconds)} idle"
            )
        else:
            self.idle_time_sub.setText("Excludes paused, sleep & lock")
            self.balance_summary_label.setText("0s active • 0s idle")

    def _refresh_dashboard_chart(self, today: date) -> None:
        if self._tracking_service is not None:
            raw_hourly = self._tracking_service.get_live_hourly_stats(today)
        else:
            raw_hourly = self._repository.get_hourly_stats(today)

        hourly: list[HourlyStats] = fill_missing_hours(raw_hourly, today)
        xs = [h.hour for h in hourly]
        ys = [h.distance_px for h in hourly]

        self.dashboard_hourly_plot.clear()
        bars = pg.BarGraphItem(x=xs, height=ys, width=0.58, brush=ACCENT_TERRACOTTA, pen=None)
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
        stats: DailyStats,
    ) -> None:
        has_service = self._tracking_service is not None
        self.toggle_tracking_button.setEnabled(has_service)
        self.stop_tracking_button.setEnabled(has_service and state != TrackingState.STOPPED)
        self.dock_telemetry.setText(f"{stats.total_distance_px:,.0f} px • {stats.total_clicks:,} clicks")

        if last_error:
            self.tracking_pill.setText("● ERROR")
        elif state == TrackingState.RUNNING:
            self.tracking_pill.setText("● TRACKING ACTIVE" if hook_healthy else "● STARTING")
            self.toggle_tracking_button.setText("Pause Tracking")
        elif state == TrackingState.PAUSED:
            self.tracking_pill.setText("● PAUSED")
            self.toggle_tracking_button.setText("Resume Tracking")
        else:
            self.tracking_pill.setText("● STOPPED")
            self.toggle_tracking_button.setText("Start Tracking")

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
