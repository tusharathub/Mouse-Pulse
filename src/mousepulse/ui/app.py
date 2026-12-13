"""PySide6 application lifecycle wrapper."""

from __future__ import annotations

import logging
import sys

from PySide6.QtWidgets import QApplication

from mousepulse.config import AppConfig, UserSettings
from mousepulse.core.service import TrackingService
from mousepulse.storage.repository import StatsRepository
from mousepulse.ui.main_window import MainWindow

logger = logging.getLogger("mousepulse.ui.app")


def run_desktop_app(
    config: AppConfig,
    settings: UserSettings,
    repository: StatsRepository,
    dpi_mode: str,
    tracking_service: TrackingService | None = None,
) -> int:
    """Create the QApplication, show MainWindow, and run the Qt event loop."""
    app = QApplication.instance()
    if app is None:
        app = QApplication(sys.argv)
    app.setApplicationName(config.app_name)
    app.setApplicationVersion(config.version)

    window = MainWindow(
        config=config,
        settings=settings,
        repository=repository,
        dpi_mode=dpi_mode,
        tracking_service=tracking_service,
    )
    if tracking_service is not None:
        app.aboutToQuit.connect(tracking_service.stop)

    window.show()
    logger.info("MousePulse UI started (DPI mode: %s)", dpi_mode)
    return app.exec()
