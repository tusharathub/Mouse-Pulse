"""Application Analytics page with foreground vs. mouse-active chart and breakdown table."""

from __future__ import annotations

from datetime import date, timedelta

import pyqtgraph as pg
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QAbstractItemView,
    QComboBox,
    QFrame,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from mousepulse.core.analytics import format_duration
from mousepulse.core.models import AppUsageStats
from mousepulse.core.service import TrackingService
from mousepulse.storage.repository import StatsRepository
from mousepulse.ui.theme import ACCENT_TERRACOTTA, BG_CHARCOAL, style_plot_widget


class AppsPage(QWidget):
    """Displays per-application usage comparison chart and detailed metrics table."""

    def __init__(
        self,
        repository: StatsRepository,
        tracking_service: TrackingService | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self._repository = repository
        self._tracking_service = tracking_service
        self._build_ui()

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(14)

        top_card = QFrame(self)
        top_card.setObjectName("SurfaceCard")
        top_bar = QHBoxLayout(top_card)
        top_bar.setContentsMargins(14, 10, 14, 10)
        top_bar.setSpacing(10)

        top_bar.addWidget(QLabel("Range:", top_card))
        self.range_combo = QComboBox(top_card)
        self.range_combo.addItem("Today", 1)
        self.range_combo.addItem("Last 7 Days", 7)
        self.range_combo.addItem("Last 30 Days", 30)
        self.range_combo.currentIndexChanged.connect(lambda _i: self.refresh())
        top_bar.addWidget(self.range_combo)

        top_bar.addSpacing(12)
        note = QLabel(
            "Foreground minutes (charcoal) vs. Mouse-active minutes (terracotta) • Window titles are never recorded",
            top_card,
        )
        note.setObjectName("KpiSubtitle")
        note.setWordWrap(True)
        top_bar.addWidget(note, stretch=1)
        layout.addWidget(top_card)

        chart_card = QFrame(self)
        chart_card.setObjectName("SurfaceCard")
        chart_layout = QVBoxLayout(chart_card)
        chart_layout.setContentsMargins(14, 12, 14, 12)
        chart_title = QLabel("Top Applications: Foreground vs. Mouse-Active Minutes", chart_card)
        chart_title.setObjectName("SectionTitle")
        chart_layout.addWidget(chart_title)

        self.comparison_plot = pg.PlotWidget(chart_card)
        style_plot_widget(self.comparison_plot, "Minutes")
        self.comparison_plot.setMinimumHeight(220)
        chart_layout.addWidget(self.comparison_plot)
        layout.addWidget(chart_card)

        self.apps_table = QTableWidget(0, 6, self)
        self.apps_table.setObjectName("AppsTable")
        self.apps_table.setAlternatingRowColors(True)
        self.apps_table.setShowGrid(False)
        self.apps_table.setMinimumHeight(240)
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
        self.apps_table.verticalHeader().setDefaultSectionSize(34)
        header = self.apps_table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        for col in range(1, 6):
            header.setSectionResizeMode(col, QHeaderView.ResizeMode.ResizeToContents)

        layout.addWidget(self.apps_table, stretch=1)

    def refresh(self) -> None:
        days = int(self.range_combo.currentData() or 1)
        end_day = date.today()
        start_day = end_day - timedelta(days=days - 1)

        if self._tracking_service is not None:
            usage = self._tracking_service.get_live_application_usage(start_day, end_day)
        else:
            usage = self._repository.get_application_usage(start_day, end_day)

        self._render_chart(usage[:8])
        self._render_table(usage)

    def _render_chart(self, top_apps: list[AppUsageStats]) -> None:
        self.comparison_plot.clear()
        if not top_apps:
            self.comparison_plot.getAxis("bottom").setTicks([[]])
            self.comparison_plot.setXRange(-0.5, 0.5, padding=0)
            self.comparison_plot.setYRange(0, 5, padding=0)
            return

        xs = list(range(len(top_apps)))
        fg_mins = [a.foreground_duration_seconds / 60.0 for a in top_apps]
        active_mins = [a.active_mouse_duration_seconds / 60.0 for a in top_apps]
        ticks = [
            [(i, a.application_name[:14]) for i, a in enumerate(top_apps)]
        ]
        self.comparison_plot.getAxis("bottom").setTicks(ticks)

        fg_bars = pg.BarGraphItem(
            x=[x - 0.18 for x in xs],
            height=fg_mins,
            width=0.34,
            brush=BG_CHARCOAL,
            pen=None,
        )
        active_bars = pg.BarGraphItem(
            x=[x + 0.18 for x in xs],
            height=active_mins,
            width=0.34,
            brush=ACCENT_TERRACOTTA,
            pen=None,
        )
        self.comparison_plot.addItem(fg_bars)
        self.comparison_plot.addItem(active_bars)
        self.comparison_plot.setXRange(-0.6, len(top_apps) - 0.4, padding=0)
        self.comparison_plot.setYRange(0, max(max(fg_mins, default=0.0) * 1.15, 1.0), padding=0)

    def _render_table(self, app_usage: list[AppUsageStats]) -> None:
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
