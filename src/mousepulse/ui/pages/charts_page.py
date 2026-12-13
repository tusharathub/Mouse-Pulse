"""Activity Charts page using PyQtGraph for hourly and daily movement trends."""

from __future__ import annotations

from datetime import date, timedelta

import pyqtgraph as pg
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QComboBox,
    QDateEdit,
    QHBoxLayout,
    QLabel,
    QVBoxLayout,
    QWidget,
)

from mousepulse.core.analytics import fill_missing_days, fill_missing_hours
from mousepulse.core.models import DailyStats, HourlyStats
from mousepulse.core.service import TrackingService
from mousepulse.storage.repository import StatsRepository


def _configure_plot_widget(plot: pg.PlotWidget, y_label: str) -> None:
    plot.setBackground("#1e293b")
    plot.showGrid(x=False, y=True, alpha=0.2)
    plot.setMenuEnabled(False)
    plot.setMouseEnabled(x=False, y=False)
    plot.getPlotItem().hideButtons()
    plot.setLabel("left", y_label, color="#94a3b8")
    for axis_name in ("left", "bottom"):
        axis = plot.getAxis(axis_name)
        axis.setPen(pg.mkPen("#475569"))
        axis.setTextPen(pg.mkPen("#cbd5e1"))


class ChartsPage(QWidget):
    """Displays hourly cursor distance, hourly clicks, and daily distance trends."""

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
        layout.setSpacing(12)

        controls = QHBoxLayout()
        controls.setSpacing(10)

        controls.addWidget(QLabel("Hourly Date:", self))
        self.date_edit = QDateEdit(self)
        self.date_edit.setCalendarPopup(True)
        self.date_edit.setDate(date.today())
        self.date_edit.setDisplayFormat("yyyy-MM-dd")
        self.date_edit.dateChanged.connect(lambda _d: self.refresh())
        controls.addWidget(self.date_edit)

        controls.addSpacing(16)
        controls.addWidget(QLabel("Trend Window:", self))
        self.trend_combo = QComboBox(self)
        self.trend_combo.addItem("Last 7 Days", 7)
        self.trend_combo.addItem("Last 14 Days", 14)
        self.trend_combo.addItem("Last 30 Days", 30)
        self.trend_combo.currentIndexChanged.connect(lambda _i: self.refresh())
        controls.addWidget(self.trend_combo)

        controls.addStretch(1)
        self.summary_label = QLabel("", self)
        self.summary_label.setObjectName("KpiSubtitle")
        controls.addWidget(self.summary_label)

        layout.addLayout(controls)

        hourly_row = QHBoxLayout()
        hourly_row.setSpacing(12)

        self.hourly_distance_plot = pg.PlotWidget(title="Hourly Cursor Distance (px)")
        _configure_plot_widget(self.hourly_distance_plot, "Pixels")
        self.hourly_distance_plot.getAxis("bottom").setTicks(
            [[(h, f"{h:02d}") for h in range(0, 24, 2)]]
        )
        hourly_row.addWidget(self.hourly_distance_plot, stretch=1)

        self.hourly_clicks_plot = pg.PlotWidget(title="Hourly Clicks")
        _configure_plot_widget(self.hourly_clicks_plot, "Clicks")
        self.hourly_clicks_plot.getAxis("bottom").setTicks(
            [[(h, f"{h:02d}") for h in range(0, 24, 2)]]
        )
        hourly_row.addWidget(self.hourly_clicks_plot, stretch=1)

        layout.addLayout(hourly_row, stretch=1)

        self.daily_trend_plot = pg.PlotWidget(title="Daily Cursor Distance Trend (px)")
        _configure_plot_widget(self.daily_trend_plot, "Pixels")
        layout.addWidget(self.daily_trend_plot, stretch=1)

    def refresh(self) -> None:
        qdate = self.date_edit.date()
        selected_day = date(qdate.year(), qdate.month(), qdate.day())
        days_window = int(self.trend_combo.currentData() or 7)
        today = date.today()
        trend_start = today - timedelta(days=days_window - 1)

        if self._tracking_service is not None:
            raw_hourly = self._tracking_service.get_live_hourly_stats(selected_day)
            raw_daily = self._tracking_service.get_live_range_summary(trend_start, today)
        else:
            raw_hourly = self._repository.get_hourly_stats(selected_day)
            raw_daily = self._repository.get_range_summary(trend_start, today)

        hourly = fill_missing_hours(raw_hourly, selected_day)
        daily = fill_missing_days(raw_daily, trend_start, today)

        self._render_hourly_distance(hourly)
        self._render_hourly_clicks(hourly)
        self._render_daily_trend(daily)

        total_day_px = sum(h.distance_px for h in hourly)
        total_day_clicks = sum(h.click_count for h in hourly)
        self.summary_label.setText(
            f"{selected_day.isoformat()}: {total_day_px:,.1f} px • {total_day_clicks:,} clicks"
        )

    def _render_hourly_distance(self, hourly: list[HourlyStats]) -> None:
        self.hourly_distance_plot.clear()
        xs = [h.hour for h in hourly]
        ys = [h.distance_px for h in hourly]
        bars = pg.BarGraphItem(x=xs, height=ys, width=0.65, brush="#3b82f6", pen=None)
        self.hourly_distance_plot.addItem(bars)
        self.hourly_distance_plot.setXRange(-0.7, 23.7, padding=0)
        self.hourly_distance_plot.setYRange(0, max(max(ys, default=0.0) * 1.15, 10.0), padding=0)

    def _render_hourly_clicks(self, hourly: list[HourlyStats]) -> None:
        self.hourly_clicks_plot.clear()
        xs = [h.hour for h in hourly]
        ys = [h.click_count for h in hourly]
        bars = pg.BarGraphItem(x=xs, height=ys, width=0.65, brush="#10b981", pen=None)
        self.hourly_clicks_plot.addItem(bars)
        self.hourly_clicks_plot.setXRange(-0.7, 23.7, padding=0)
        self.hourly_clicks_plot.setYRange(0, max(max(ys, default=0) * 1.15, 5.0), padding=0)

    def _render_daily_trend(self, daily: list[DailyStats]) -> None:
        self.daily_trend_plot.clear()
        xs = list(range(len(daily)))
        ys = [d.total_distance_px for d in daily]
        step = max(1, len(daily) // 10)
        ticks = [
            [(i, daily[i].date.strftime("%m-%d")) for i in range(0, len(daily), step)]
        ]
        self.daily_trend_plot.getAxis("bottom").setTicks(ticks)
        if xs:
            curve = pg.PlotDataItem(
                x=xs,
                y=ys,
                pen=pg.mkPen("#f59e0b", width=2.5),
                symbol="o",
                symbolSize=7,
                symbolBrush="#fbbf24",
                symbolPen=None,
            )
            self.daily_trend_plot.addItem(curve)
            self.daily_trend_plot.setXRange(-0.5, max(len(xs) - 0.5, 0.5), padding=0)
            self.daily_trend_plot.setYRange(0, max(max(ys, default=0.0) * 1.15, 10.0), padding=0)
