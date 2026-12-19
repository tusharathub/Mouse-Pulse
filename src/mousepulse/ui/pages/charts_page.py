"""Activity Charts page using PyQtGraph for hourly and daily movement trends."""

from __future__ import annotations

from datetime import date, timedelta

import pyqtgraph as pg
from PySide6.QtWidgets import (
    QComboBox,
    QDateEdit,
    QFrame,
    QHBoxLayout,
    QLabel,
    QVBoxLayout,
    QWidget,
)

from mousepulse.core.analytics import fill_missing_days, fill_missing_hours
from mousepulse.core.models import DailyStats, HourlyStats
from mousepulse.core.service import TrackingService
from mousepulse.storage.repository import StatsRepository
from mousepulse.ui.theme import (
    ACCENT_MOSS,
    ACCENT_TERRACOTTA,
    BG_CHARCOAL,
    style_plot_widget,
)
from mousepulse.ui.widgets import ResponsiveSplitPanel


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
        layout.setSpacing(14)

        controls_card = QFrame(self)
        controls_card.setObjectName("SurfaceCard")
        controls = QHBoxLayout(controls_card)
        controls.setContentsMargins(14, 10, 14, 10)
        controls.setSpacing(10)

        controls.addWidget(QLabel("Date:", controls_card))
        self.date_edit = QDateEdit(controls_card)
        self.date_edit.setCalendarPopup(True)
        self.date_edit.setDate(date.today())
        self.date_edit.setDisplayFormat("yyyy-MM-dd")
        self.date_edit.dateChanged.connect(lambda _d: self.refresh())
        controls.addWidget(self.date_edit)

        controls.addSpacing(12)
        controls.addWidget(QLabel("Trend Window:", controls_card))
        self.trend_combo = QComboBox(controls_card)
        self.trend_combo.addItem("Last 7 Days", 7)
        self.trend_combo.addItem("Last 14 Days", 14)
        self.trend_combo.addItem("Last 30 Days", 30)
        self.trend_combo.currentIndexChanged.connect(lambda _i: self.refresh())
        controls.addWidget(self.trend_combo)

        controls.addStretch(1)
        self.summary_label = QLabel("", controls_card)
        self.summary_label.setObjectName("KpiSubtitle")
        controls.addWidget(self.summary_label)

        layout.addWidget(controls_card)

        dist_card = QFrame(self)
        dist_card.setObjectName("SurfaceCard")
        dist_layout = QVBoxLayout(dist_card)
        dist_layout.setContentsMargins(14, 12, 14, 12)
        dist_title = QLabel("Hourly Cursor Distance (px)", dist_card)
        dist_title.setObjectName("SectionTitle")
        dist_layout.addWidget(dist_title)
        self.hourly_distance_plot = pg.PlotWidget(dist_card)
        style_plot_widget(self.hourly_distance_plot, "Pixels")
        self.hourly_distance_plot.setMinimumHeight(210)
        self.hourly_distance_plot.getAxis("bottom").setTicks(
            [[(h, f"{h:02d}") for h in range(0, 24, 2)]]
        )
        dist_layout.addWidget(self.hourly_distance_plot)

        clicks_card = QFrame(self)
        clicks_card.setObjectName("SurfaceCard")
        clicks_layout = QVBoxLayout(clicks_card)
        clicks_layout.setContentsMargins(14, 12, 14, 12)
        clicks_title = QLabel("Hourly Click Activity", clicks_card)
        clicks_title.setObjectName("SectionTitle")
        clicks_layout.addWidget(clicks_title)
        self.hourly_clicks_plot = pg.PlotWidget(clicks_card)
        style_plot_widget(self.hourly_clicks_plot, "Clicks")
        self.hourly_clicks_plot.setMinimumHeight(210)
        self.hourly_clicks_plot.getAxis("bottom").setTicks(
            [[(h, f"{h:02d}") for h in range(0, 24, 2)]]
        )
        clicks_layout.addWidget(self.hourly_clicks_plot)

        self.hourly_split = ResponsiveSplitPanel(
            dist_card,
            clicks_card,
            breakpoint=680,
            parent=self,
        )
        layout.addWidget(self.hourly_split)

        trend_card = QFrame(self)
        trend_card.setObjectName("SurfaceCard")
        trend_layout = QVBoxLayout(trend_card)
        trend_layout.setContentsMargins(14, 12, 14, 12)
        trend_title = QLabel("Daily Cursor Distance Trend (px)", trend_card)
        trend_title.setObjectName("SectionTitle")
        trend_layout.addWidget(trend_title)
        self.daily_trend_plot = pg.PlotWidget(trend_card)
        style_plot_widget(self.daily_trend_plot, "Pixels")
        self.daily_trend_plot.setMinimumHeight(220)
        trend_layout.addWidget(self.daily_trend_plot)

        layout.addWidget(trend_card, stretch=1)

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
        bars = pg.BarGraphItem(x=xs, height=ys, width=0.60, brush=ACCENT_TERRACOTTA, pen=None)
        self.hourly_distance_plot.addItem(bars)
        self.hourly_distance_plot.setXRange(-0.7, 23.7, padding=0)
        self.hourly_distance_plot.setYRange(0, max(max(ys, default=0.0) * 1.15, 10.0), padding=0)

    def _render_hourly_clicks(self, hourly: list[HourlyStats]) -> None:
        self.hourly_clicks_plot.clear()
        xs = [h.hour for h in hourly]
        ys = [h.click_count for h in hourly]
        bars = pg.BarGraphItem(x=xs, height=ys, width=0.60, brush=ACCENT_MOSS, pen=None)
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
                pen=pg.mkPen(BG_CHARCOAL, width=2.4),
                symbol="o",
                symbolSize=8,
                symbolBrush=ACCENT_TERRACOTTA,
                symbolPen=pg.mkPen(BG_CHARCOAL, width=1.2),
            )
            self.daily_trend_plot.addItem(curve)
            self.daily_trend_plot.setXRange(-0.5, max(len(xs) - 0.5, 0.5), padding=0)
            self.daily_trend_plot.setYRange(0, max(max(ys, default=0.0) * 1.15, 10.0), padding=0)
