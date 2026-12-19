"""PySide6 desktop interface package for MousePulse."""

from mousepulse.ui.app import ensure_qt_application, run_desktop_app
from mousepulse.ui.main_window import MainWindow
from mousepulse.ui.splash import SplashScreen
from mousepulse.ui.tray import MousePulseTrayController, create_app_icon

__all__ = [
    "MainWindow",
    "MousePulseTrayController",
    "SplashScreen",
    "create_app_icon",
    "ensure_qt_application",
    "run_desktop_app",
]
