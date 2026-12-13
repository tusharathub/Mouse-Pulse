"""PySide6 desktop interface package for MousePulse."""

from mousepulse.ui.app import run_desktop_app
from mousepulse.ui.main_window import MainWindow
from mousepulse.ui.tray import MousePulseTrayController, create_app_icon

__all__ = ["MainWindow", "MousePulseTrayController", "create_app_icon", "run_desktop_app"]
