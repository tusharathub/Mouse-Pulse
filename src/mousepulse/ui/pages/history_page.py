"""History page providing daily, weekly, and monthly reports with PyQtGraph trends."""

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

from mousepulse.core.analytics import (
    aggregate_monthly_reports,
    aggregate_weekly_reports,
    format_duration,
)
from mousepulse.core.models import DailyStats
from mousepulse.core.service import TrackingService
from mousepulse.storage.repository import StatsRepository
from mousepulse.ui.theme import ACCENT_TERRACOTTA, style_plot_widget


class HistoryPage(QWidget):
    """Displays historical daily, weekly, and monthly reports and comparison charts."""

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

        controls_card = QFrame(self)
        controls_card.setObjectName("SurfaceCard")
        controls = QHBoxLayout(controls_card)
        controls.setContentsMargins(14, 10, 14, 10)
        controls.setSpacing(10)

        controls.addWidget(QLabel("Report Granularity:", controls_card))
        self.granularity_combo = QComboBox(controls_card)
        self.granularity_combo.addItem("Daily Reports", "daily")
        self.granularity_combo.addItem("Weekly Reports", "weekly")
        self.granularity_combo.addItem("Monthly Reports", "monthly")
        self.granularity_combo.currentIndexChanged.connect(lambda _i: self.refresh())
        controls.addWidget(self.granularity_combo)

        controls.addStretch(1)
        self.totals_label = QLabel("", controls_card)
        self.totals_label.setObjectName("KpiSubtitle")
        controls.addWidget(self.totals_label)
        layout.addWidget(controls_card)

        chart_card = QFrame(self)
        chart_card.setObjectName("SurfaceCard")
        chart_layout = QVBoxLayout(chart_card)
        chart_layout.setContentsMargins(14, 12, 14, 12)
        self.chart_title_label = QLabel("Daily Cursor Distance (px)", chart_card)
        self.chart_title_label.setObjectName("SectionTitle")
        chart_layout.addWidget(self.chart_title_label)

        self.history_plot = pg.PlotWidget(chart_card)
        style_plot_widget(self.history_plot, "Pixels")
        self.history_plot.setMinimumHeight(210)
        chart_layout.addWidget(self.history_plot)
        layout.addWidget(chart_card)

        self.history_table = QTableWidget(0, 8, self)
        self.history_table.setObjectName("AppsTable")
        self.history_table.setAlternatingRowColors(True)
        self.history_table.setShowGrid(False)
        self.history_table.setMinimumHeight(240)
        self.history_table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.history_table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.history_table.verticalHeader().setVisible(False)
        self.history_table.verticalHeader().setDefaultSectionSize(34)
        layout.addWidget(self.history_table, stretch=1)

    def refresh(self) -> None:
        end_day = date.today()
        start_day = end_day - timedelta(days=365)
        if self._tracking_service is not None:
            daily_rows = self._tracking_service.get_live_range_summary(start_day, end_day)
        else:
            daily_rows = self._repository.get_range_summary(start_day, end_day)

        mode = str(self.granularity_combo.currentData() or "daily")
        total_px = sum(r.total_distance_px for r in daily_rows)
        total_clicks = sum(r.total_clicks for r in daily_rows)
        self.totals_label.setText(
            f"Recorded days: {len(daily_rows)} • Total: {total_px:,.1f} px • {total_clicks:,} clicks"
        )

        if mode == "daily":
            self._render_daily(daily_rows)
        elif mode == "weekly":
            self._render_periods(aggregate_weekly_reports(daily_rows), "Week")
        else:
            self._render_periods(aggregate_monthly_reports(daily_rows), "Month")

    def _render_daily(self, daily_rows: list[DailyStats]) -> None:
        ordered = sorted(daily_rows, key=lambda r: r.date, reverse=True)
        headers = [
            "Date",
            "Distance (px)",
            "Total Clicks",
            "Left / Right / Middle",
            "Scrolls",
            "Active Time",
            "Idle Time",
            "Move Events",
        ]
        self.history_table.setColumnCount(len(headers))
        self.history_table.setHorizontalHeaderLabels(headers)
        self._configure_table_headers()

        self.history_table.setRowCount(len(ordered))
        for idx, row in enumerate(ordered):
            values = (
                row.date.isoformat(),
                f"{row.total_distance_px:,.1f}",
                f"{row.total_clicks:,}",
                f"{row.total_left_clicks:,} / {row.total_right_clicks:,} / {row.total_middle_clicks:,}",
                f"{row.total_scroll_events:,}",
                format_duration(row.active_time_seconds),
                format_duration(row.idle_time_seconds),
                f"{row.movement_event_count:,}",
            )
            self._set_row(idx, values)

        chart_rows = list(reversed(ordered[:14]))
        labels = [r.date.strftime("%m-%d") for r in chart_rows]
        heights = [r.total_distance_px for r in chart_rows]
        self._render_bar_chart(labels, heights, "Daily Cursor Distance (px)")

    def _render_periods(self, reports: list, period_col_title: str) -> None:
        headers = [
            period_col_title,
            "Days",
            "Total Distance (px)",
            "Avg / Day (px)",
            "Total Clicks",
            "Scrolls",
            "Active Time",
            "Idle Time",
        ]
        self.history_table.setColumnCount(len(headers))
        self.history_table.setHorizontalHeaderLabels(headers)
        self._configure_table_headers()

        self.history_table.setRowCount(len(reports))
        for idx, rep in enumerate(reports):
            values = (
                rep.period_label,
                str(rep.days_tracked),
                f"{rep.total_distance_px:,.1f}",
                f"{rep.avg_daily_distance_px:,.1f}",
                f"{rep.total_clicks:,}",
                f"{rep.total_scroll_events:,}",
                format_duration(rep.active_time_seconds),
                format_duration(rep.idle_time_seconds),
            )
            self._set_row(idx, values)

        chart_reports = list(reversed(reports[:12]))
        labels = [r.period_label.split(" ")[0] for r in chart_reports]
        heights = [r.total_distance_px for r in chart_reports]
        self._render_bar_chart(labels, heights, f"{period_col_title}ly Cursor Distance (px)")

    def _configure_table_headers(self) -> None:
        header = self.history_table.horizontalHeader()
        header.setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        for col in range(1, self.history_table.columnCount()):
            header.setSectionResizeMode(col, QHeaderView.ResizeMode.ResizeToContents)

    def _set_row(self, row_idx: int, values: tuple[str, ...]) -> None:
        for col_idx, val in enumerate(values):
            item = QTableWidgetItem(val)
            if col_idx >= 1:
                item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            self.history_table.setItem(row_idx, col_idx, item)

    def _render_bar_chart(self, labels: list[str], heights: list[float], title: str) -> None:
        self.chart_title_label.setText(title)
        self.history_plot.clear()
        if not labels:
            self.history_plot.getAxis("bottom").setTicks([[]])
            self.history_plot.setXRange(-0.5, 0.5, padding=0)
            self.history_plot.setYRange(0, 10, padding=0)
            return

        xs = list(range(len(labels)))
        self.history_plot.getAxis("bottom").setTicks([[(i, lbl) for i, lbl in enumerate(labels)]])
        bars = pg.BarGraphItem(x=xs, height=heights, width=0.58, brush=ACCENT_TERRACOTTA, pen=None)
        self.history_plot.addItem(bars)
        self.history_plot.setXRange(-0.6, len(labels) - 0.4, padding=0)
        self.history_plot.setYRange(0, max(max(heights, default=0.0) * 1.15, 10.0), padding=0)
