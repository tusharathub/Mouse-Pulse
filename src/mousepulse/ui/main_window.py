"""PySide6 main window shell for MousePulse."""

from __future__ import annotations

from datetime import date

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMainWindow,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from mousepulse.config import AppConfig, UserSettings
from mousepulse.storage.repository import StatsRepository


class MainWindow(QMainWindow):
    """Primary desktop window hosting navigation and analytics pages."""

    def __init__(
        self,
        config: AppConfig,
        settings: UserSettings,
        repository: StatsRepository,
        dpi_mode: str,
    ) -> None:
        super().__init__()
        self._config = config
        self._settings = settings
        self._repository = repository
        self._dpi_mode = dpi_mode

        self.setWindowTitle(f"{config.app_name} v{config.version}")
        self.resize(1080, 700)
        self.setMinimumSize(860, 560)

        self._build_ui()
        self._refresh_foundation_status()

    def _build_ui(self) -> None:
        root = QWidget(self)
        root_layout = QHBoxLayout(root)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)

        # Left navigation rail
        sidebar = QFrame(root)
        sidebar.setObjectName("Sidebar")
        sidebar.setFixedWidth(210)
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

        self.header_title = QLabel("Dashboard", header)
        self.header_title.setObjectName("PageTitle")
        header_layout.addWidget(self.header_title)
        header_layout.addStretch(1)

        self.tracking_pill = QLabel("Phase 1 Foundation Ready", header)
        self.tracking_pill.setObjectName("StatusPill")
        header_layout.addWidget(self.tracking_pill)

        content_layout.addWidget(header)

        self.pages = QStackedWidget(content_container)
        self.dashboard_summary_label = QLabel("", self.pages)
        self.dashboard_summary_label.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeft)
        self.dashboard_summary_label.setWordWrap(True)
        self.dashboard_summary_label.setObjectName("InfoCard")

        self.pages.addWidget(self.dashboard_summary_label)
        self.pages.addWidget(
            self._make_placeholder_page(
                "Activity Charts",
                "Hourly cursor distance, click volume, and daily movement trends will appear here in Phase 6.",
            )
        )
        self.pages.addWidget(
            self._make_placeholder_page(
                "Application Analytics",
                "Foreground application duration and mouse-active breakdowns will appear here in Phase 5–6.",
            )
        )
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

    def _refresh_foundation_status(self) -> None:
        healthy, db_msg = self._repository.check_health()
        today_stats = self._repository.get_daily_summary(date.today())

        self.dashboard_summary_label.setText(
            f"Today ({today_stats.date.isoformat()})\n\n"
            f"• Cursor Distance: {today_stats.total_distance_px:,.1f} px\n"
            f"• Total Clicks: {today_stats.total_clicks:,} "
            f"(L: {today_stats.total_left_clicks:,} / R: {today_stats.total_right_clicks:,} / M: {today_stats.total_middle_clicks:,})\n"
            f"• Scroll Events: {today_stats.total_scroll_events:,}\n"
            f"• Active Mouse Time: {today_stats.active_time_seconds:.1f}s\n"
            f"• Idle Time: {today_stats.idle_time_seconds:.1f}s\n\n"
            f"System Diagnostics\n"
            f"• Database: {db_msg}\n"
            f"• Storage Path: {self._config.db_path}\n"
            f"• DPI Awareness: {self._dpi_mode}\n"
            f"• Idle Threshold: {self._settings.idle_threshold_seconds}s"
        )

        status_prefix = "DB OK" if healthy else "DB ERROR"
        self.statusBar().showMessage(
            f"{status_prefix} | DPI: {self._dpi_mode} | {self._config.db_path}"
        )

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
                background-color: #1d4ed8;
                color: #eff6ff;
                padding: 5px 12px;
                border-radius: 12px;
                font-size: 12px;
                font-weight: 600;
            }
            #InfoCard {
                background-color: #1e293b;
                border: 1px solid #334155;
                border-radius: 10px;
                padding: 20px;
                font-size: 14px;
                color: #e2e8f0;
            }
            QStatusBar {
                background-color: #111827;
                color: #94a3b8;
                border-top: 1px solid #1f2937;
            }
            """
        )
