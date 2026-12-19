"""PySide6 application lifecycle wrapper."""

from __future__ import annotations

import logging
import sys

from PySide6.QtWidgets import QApplication

from mousepulse.config import AppConfig, UserSettings
from mousepulse.core.models import TrackingState
from mousepulse.core.service import TrackingService
from mousepulse.storage.repository import StatsRepository
from mousepulse.ui.main_window import MainWindow
from mousepulse.ui.splash import SplashScreen
from mousepulse.ui.theme import APP_STYLESHEET
from mousepulse.ui.tray import create_app_icon

logger = logging.getLogger("mousepulse.ui.app")


def ensure_qt_application(config: AppConfig) -> QApplication:
    """Create or configure the shared QApplication instance."""
    app = QApplication.instance()
    if app is None:
        app = QApplication(sys.argv)
    app.setApplicationName(config.app_name)
    app.setApplicationVersion(config.version)
    app.setWindowIcon(create_app_icon(TrackingState.RUNNING))
    if app.styleSheet() != APP_STYLESHEET:
        app.setStyleSheet(APP_STYLESHEET)
    return app


def run_desktop_app(
    config: AppConfig,
    settings: UserSettings,
    repository: StatsRepository,
    dpi_mode: str,
    tracking_service: TrackingService | None = None,
    *,
    start_minimized: bool = False,
    splash: SplashScreen | None = None,
    splash_min_ms: int = 1100,
) -> int:
    """Create the QApplication, show MainWindow, and run the Qt event loop."""
    app = ensure_qt_application(config)

    if splash is not None and not start_minimized:
        splash.set_progress(92, "Building analytics dashboard...")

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
        if splash is not None:
            splash.close()
        window.hide()
        logger.info("MousePulse started minimized to system tray (DPI mode: %s)", dpi_mode)
    elif splash is not None:
        splash.finish(window, min_display_ms=splash_min_ms)
        logger.info("MousePulse UI started with splash (DPI mode: %s)", dpi_mode)
    else:
        window.show()
        logger.info("MousePulse UI started (DPI mode: %s)", dpi_mode)

    return app.exec()
