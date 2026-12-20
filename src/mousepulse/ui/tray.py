"""System tray controller and state-aware icon rendering for MousePulse."""

from __future__ import annotations

from collections.abc import Callable
from datetime import date

from PySide6.QtCore import QObject, QPoint, QTimer, Qt
from PySide6.QtGui import QAction, QColor, QIcon, QPainter, QPen, QPixmap, QPolygon
from PySide6.QtWidgets import QMenu, QSystemTrayIcon

from mousepulse.core.models import TrackingState
from mousepulse.core.service import TrackingService


def create_app_icon(state: TrackingState = TrackingState.RUNNING) -> QIcon:
    """Render a crisp 32x32 MousePulse icon with a tracking-state indicator dot."""
    pixmap = QPixmap(32, 32)
    pixmap.fill(Qt.GlobalColor.transparent)

    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)

    # Rounded matte-black badge background
    painter.setBrush(QColor("#1A1B19"))
    painter.setPen(QPen(QColor("#AEADA4"), 1.5))
    painter.drawRoundedRect(2, 2, 28, 28, 5, 5)

    # Stylized ivory cursor arrow
    cursor_poly = QPolygon(
        [
            QPoint(9, 7),
            QPoint(9, 22),
            QPoint(13, 18),
            QPoint(16, 24),
            QPoint(19, 22),
            QPoint(16, 17),
            QPoint(21, 16),
        ]
    )
    painter.setBrush(QColor("#EBEAE2"))
    painter.setPen(Qt.PenStyle.NoPen)
    painter.drawPolygon(cursor_poly)

    # Status indicator dot
    dot_color = {
        TrackingState.RUNNING: QColor("#FF501F"),
        TrackingState.PAUSED: QColor("#FFB078"),
        TrackingState.STOPPED: QColor("#9C9B93"),
    }.get(state, QColor("#9C9B93"))
    painter.setBrush(dot_color)
    painter.setPen(QPen(QColor("#1A1B19"), 1.5))
    painter.drawEllipse(20, 20, 9, 9)

    painter.end()
    return QIcon(pixmap)


class MousePulseTrayController(QObject):
    """Manages the Windows system tray icon, menu actions, and visible tracking status."""

    def __init__(
        self,
        *,
        tracking_service: TrackingService | None,
        on_open: Callable[[], None],
        on_toggle_tracking: Callable[[], None],
        on_stop_tracking: Callable[[], None],
        on_quit: Callable[[], None],
        parent: QObject | None = None,
    ) -> None:
        super().__init__(parent)
        self._tracking_service = tracking_service
        self._on_open = on_open
        self._on_toggle_tracking = on_toggle_tracking
        self._on_stop_tracking = on_stop_tracking
        self._on_quit = on_quit
        self._notified_background = False

        self._icons: dict[TrackingState, QIcon] = {
            state: create_app_icon(state) for state in TrackingState
        }

        self._tray = QSystemTrayIcon(self._icons[TrackingState.STOPPED], self)
        self._menu = QMenu()

        self.open_action = QAction("Open MousePulse", self._menu)
        self.open_action.triggered.connect(self._on_open)
        self._menu.addAction(self.open_action)

        self._menu.addSeparator()

        self.toggle_action = QAction("Start Tracking", self._menu)
        self.toggle_action.triggered.connect(self._on_toggle_tracking)
        self._menu.addAction(self.toggle_action)

        self.stop_action = QAction("Stop Tracking", self._menu)
        self.stop_action.triggered.connect(self._on_stop_tracking)
        self._menu.addAction(self.stop_action)

        self._menu.addSeparator()

        self.quit_action = QAction("Quit MousePulse", self._menu)
        self.quit_action.triggered.connect(self._on_quit)
        self._menu.addAction(self.quit_action)

        self._tray.setContextMenu(self._menu)
        self._tray.activated.connect(self._on_activated)

        self._timer = QTimer(self)
        self._timer.setInterval(2000)
        self._timer.timeout.connect(self.refresh)

    @property
    def is_available(self) -> bool:
        return QSystemTrayIcon.isSystemTrayAvailable()

    def show(self) -> bool:
        """Display the tray icon if the OS supports a system tray."""
        self.refresh()
        if not self.is_available:
            return False
        self._tray.show()
        self._timer.start()
        return True

    def hide(self) -> None:
        """Stop tray updates and remove the icon from the notification area."""
        self._timer.stop()
        self._tray.hide()

    def notify_minimized_once(self) -> None:
        """Show a one-time notice explaining MousePulse remains active in the tray."""
        if self._notified_background or not self.is_available or not self._tray.isVisible():
            return
        self._notified_background = True
        self._tray.showMessage(
            "MousePulse",
            "MousePulse is running in the background. Right-click the tray icon to pause or quit.",
            QSystemTrayIcon.MessageIcon.Information,
            3000,
        )

    def refresh(self) -> None:
        """Synchronize tray icon badge, menu labels, and tooltip with tracking state."""
        if self._tracking_service is None:
            state = TrackingState.STOPPED
            distance_px = 0.0
            clicks = 0
        else:
            state = self._tracking_service.state
            today = self._tracking_service.get_live_daily_stats(date.today())
            distance_px = today.total_distance_px
            clicks = today.total_clicks

        self._tray.setIcon(self._icons[state])

        has_service = self._tracking_service is not None
        self.toggle_action.setEnabled(has_service)
        self.stop_action.setEnabled(has_service and state != TrackingState.STOPPED)

        if state == TrackingState.RUNNING:
            self.toggle_action.setText("Pause Tracking")
            state_text = "Tracking Active"
        elif state == TrackingState.PAUSED:
            self.toggle_action.setText("Resume Tracking")
            state_text = "Paused"
        else:
            self.toggle_action.setText("Start Tracking")
            state_text = "Stopped"

        self._tray.setToolTip(
            f"MousePulse — {state_text}\n"
            f"Today: {distance_px:,.0f} px • {clicks:,} clicks"
        )

    def _on_activated(self, reason: QSystemTrayIcon.ActivationReason) -> None:
        if reason in (
            QSystemTrayIcon.ActivationReason.Trigger,
            QSystemTrayIcon.ActivationReason.DoubleClick,
        ):
            self._on_open()
