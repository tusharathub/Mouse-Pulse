"""Frameless Warm Ivory & Charcoal startup splash screen for MousePulse."""

from __future__ import annotations

import time
from collections.abc import Callable

from PySide6.QtCore import QPointF, Qt, QTimer
from PySide6.QtGui import QColor, QGuiApplication, QPainter, QPen, QPixmap, QPolygonF
from PySide6.QtWidgets import (
    QApplication,
    QFrame,
    QHBoxLayout,
    QLabel,
    QProgressBar,
    QVBoxLayout,
    QWidget,
)

from mousepulse.ui.theme import ACCENT_TERRACOTTA, BG_CANVAS, BG_CHARCOAL
from mousepulse.ui.widgets import CrosshairDivider


def render_splash_emblem(logical_size: int = 44) -> QPixmap:
    """Render a HiDPI charcoal, ivory, and terracotta MousePulse cursor emblem."""
    scale = 2
    px = logical_size * scale
    pixmap = QPixmap(px, px)
    pixmap.fill(Qt.GlobalColor.transparent)

    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)

    s = float(px)
    margin = s * 0.04
    radius = s * 0.16
    painter.setBrush(QColor(BG_CHARCOAL))
    painter.setPen(Qt.PenStyle.NoPen)
    painter.drawRoundedRect(
        margin,
        margin,
        s - 2.0 * margin,
        s - 2.0 * margin,
        radius,
        radius,
    )

    cursor_points = [
        (0.29, 0.21),
        (0.29, 0.71),
        (0.43, 0.57),
        (0.52, 0.77),
        (0.62, 0.72),
        (0.52, 0.53),
        (0.69, 0.50),
    ]
    poly = QPolygonF([QPointF(x * s, y * s) for x, y in cursor_points])
    painter.setBrush(QColor(BG_CANVAS))
    painter.setPen(Qt.PenStyle.NoPen)
    painter.drawPolygon(poly)

    dot_d = s * 0.22
    painter.setBrush(QColor(ACCENT_TERRACOTTA))
    painter.setPen(QPen(QColor(BG_CHARCOAL), max(2.0, s * 0.045)))
    painter.drawEllipse(int(s * 0.64), int(s * 0.64), int(dot_d), int(dot_d))
    painter.end()

    pixmap.setDevicePixelRatio(float(scale))
    return pixmap


class SplashScreen(QWidget):
    """Branded frameless startup splash with live step status and progress."""

    def __init__(self, version: str, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._shown_at_mono: float | None = None
        self._progress = 0
        self._finishing = False

        self.setObjectName("SplashWindow")
        self.setWindowFlags(
            Qt.WindowType.SplashScreen
            | Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setFixedSize(448, 256)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)

        self.card = QFrame(self)
        self.card.setObjectName("SplashCard")
        outer.addWidget(self.card)

        card_layout = QVBoxLayout(self.card)
        card_layout.setContentsMargins(24, 22, 24, 20)
        card_layout.setSpacing(14)

        # Top brand row: emblem + title/tagline + version pill
        header_row = QHBoxLayout()
        header_row.setContentsMargins(0, 0, 0, 0)
        header_row.setSpacing(14)

        emblem_label = QLabel(self.card)
        emblem_label.setPixmap(render_splash_emblem(44))
        emblem_label.setFixedSize(44, 44)
        header_row.addWidget(emblem_label, alignment=Qt.AlignmentFlag.AlignVCenter)

        title_col = QVBoxLayout()
        title_col.setContentsMargins(0, 0, 0, 0)
        title_col.setSpacing(2)

        self.title_label = QLabel("MousePulse", self.card)
        self.title_label.setObjectName("SplashTitle")
        self.subtitle_label = QLabel("LOCAL-FIRST CURSOR ANALYTICS", self.card)
        self.subtitle_label.setObjectName("SplashSubtitle")

        title_col.addWidget(self.title_label)
        title_col.addWidget(self.subtitle_label)
        header_row.addLayout(title_col, stretch=1)

        self.version_badge = QLabel(f"v{version}", self.card)
        self.version_badge.setObjectName("SplashVersionBadge")
        header_row.addWidget(self.version_badge, alignment=Qt.AlignmentFlag.AlignTop)

        card_layout.addLayout(header_row)
        card_layout.addWidget(CrosshairDivider(self.card))
        card_layout.addStretch(1)

        # Live startup step + progress bar
        status_row = QHBoxLayout()
        status_row.setContentsMargins(0, 0, 0, 0)
        status_row.setSpacing(8)

        self.status_label = QLabel("Starting MousePulse...", self.card)
        self.status_label.setObjectName("SplashStatus")
        self.percent_label = QLabel("0%", self.card)
        self.percent_label.setObjectName("SplashPercent")
        self.percent_label.setAlignment(
            Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
        )

        status_row.addWidget(self.status_label, stretch=1)
        status_row.addWidget(self.percent_label)
        card_layout.addLayout(status_row)

        self.progress_bar = QProgressBar(self.card)
        self.progress_bar.setObjectName("SplashProgress")
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.progress_bar.setTextVisible(False)
        card_layout.addWidget(self.progress_bar)

        card_layout.addStretch(1)

        # Privacy footer
        self.footer_label = QLabel(
            "100% local SQLite  •  No keystrokes  •  No screenshots",
            self.card,
        )
        self.footer_label.setObjectName("SplashFooter")
        card_layout.addWidget(self.footer_label)

        self._center_on_primary_screen()

    def _center_on_primary_screen(self) -> None:
        screen = QGuiApplication.primaryScreen()
        if screen is None:
            return
        geo = screen.availableGeometry()
        x = geo.x() + (geo.width() - self.width()) // 2
        y = geo.y() + (geo.height() - self.height()) // 2
        self.move(x, y)

    def showEvent(self, event) -> None:  # type: ignore[override]
        super().showEvent(event)
        if self._shown_at_mono is None:
            self._shown_at_mono = time.monotonic()

    @property
    def progress(self) -> int:
        return self._progress

    def set_progress(self, value: int, message: str | None = None) -> None:
        """Update progress bar percentage and optional startup status text."""
        clamped = max(0, min(100, int(value)))
        self._progress = clamped
        self.progress_bar.setValue(clamped)
        self.percent_label.setText(f"{clamped}%")
        if message is not None:
            self.status_label.setText(message)
        app = QApplication.instance()
        if app is not None and self.isVisible():
            app.processEvents()

    def remaining_ms(self, min_display_ms: int = 1100) -> int:
        """Return milliseconds left before ``min_display_ms`` has elapsed."""
        if min_display_ms <= 0 or self._shown_at_mono is None:
            return 0
        elapsed_ms = (time.monotonic() - self._shown_at_mono) * 1000.0
        return max(0, int(round(min_display_ms - elapsed_ms)))

    def finish(
        self,
        window: QWidget,
        *,
        min_display_ms: int = 1100,
        on_complete: Callable[[], None] | None = None,
    ) -> None:
        """Show ``window`` and close the splash after ``min_display_ms``."""
        if self._finishing:
            return
        self._finishing = True
        self.set_progress(100, "Ready")

        def _reveal() -> None:
            # Show the main window before closing splash so Qt never sees zero open windows.
            window.show()
            window.raise_()
            window.activateWindow()
            self.close()
            self.deleteLater()
            if on_complete is not None:
                on_complete()

        delay_ms = self.remaining_ms(min_display_ms)
        if delay_ms <= 0:
            _reveal()
        else:
            QTimer.singleShot(delay_ms, _reveal)
