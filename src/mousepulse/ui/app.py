"""PySide6 application lifecycle wrapper."""

from __future__ import annotations

import logging
import sys

from PySide6.QtWidgets import QApplication

from mousepulse.config import AppConfig, UserSettings
from mousepulse.core.service import TrackingService
from mousepulse.storage.repository import StatsRepository
from mousepulse.ui.main_window import MainWindow
from mousepulse.ui.theme import APP_STYLESHEET

logger = logging.getLogger("mousepulse.ui.app")


def run_desktop_app(
    config: AppConfig,
    settings: UserSettings,
    repository: StatsRepository,
    dpi_mode: str,
    tracking_service: TrackingService | None = None,
    *,
    start_minimized: bool = False,
) -> int:
    """Create the QApplication, show MainWindow, and run the Qt event loop."""
    app = QApplication.instance()
    if app is None:
        app = QApplication(sys.argv)
    app.setApplicationName(config.app_name)
    app.setApplicationVersion(config.version)
    app.setStyleSheet(APP_STYLESHEET)

    window = MainWindow(
        config=config,
        settings=settings,
        repository=repository,
        dpi_mode=dpi_mode,
        tracking_service=tracking_service,
    )

    tray_active = window.tray_controller is not None and window.tray_controller.is_available
    if tray_active:
        app.setQuitOnLastWindowClosed(False)

    app.aboutToQuit.connect(window.shutdown_cleanly)

    if start_minimized and tray_active:
        window.hide()
        logger.info("MousePulse started minimized to system tray (DPI mode: %s)", dpi_mode)
    else:
        window.show()
        logger.info("MousePulse UI started (DPI mode: %s)", dpi_mode)

    return app.exec()
