"""Headless/offscreen unit tests for the MousePulse startup splash screen."""

from __future__ import annotations

import os
from pathlib import Path

from PySide6.QtCore import QEventLoop, QTimer
from PySide6.QtWidgets import QApplication, QWidget

from mousepulse.config import AppConfig
from mousepulse.ui.app import ensure_qt_application
from mousepulse.ui.splash import SplashScreen, render_splash_emblem


def test_splash_emblem_is_hidpi() -> None:
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    _ = QApplication.instance() or QApplication([])

    pixmap = render_splash_emblem(44)
    assert not pixmap.isNull()
    assert pixmap.devicePixelRatio() == 2.0
    assert pixmap.width() == 88
    assert pixmap.height() == 88


def test_splash_progress_updates_and_immediate_finish() -> None:
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    _ = QApplication.instance() or QApplication([])

    splash = SplashScreen(version="0.1.0")
    assert splash.version_badge.text() == "v0.1.0"

    splash.show()
    splash.set_progress(-10, "Booting...")
    assert splash.progress == 0
    assert splash.percent_label.text() == "0%"
    assert splash.status_label.text() == "Booting..."

    splash.set_progress(150, "Loaded")
    assert splash.progress == 100
    assert splash.percent_label.text() == "100%"
    assert splash.status_label.text() == "Loaded"

    target = QWidget()
    completed: list[bool] = []
    splash.finish(target, min_display_ms=0, on_complete=lambda: completed.append(True))

    assert target.isVisible() is True
    assert splash.isVisible() is False
    assert completed == [True]
    target.close()


def test_splash_delayed_finish_reveals_window_after_min_duration() -> None:
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    _ = QApplication.instance() or QApplication([])

    splash = SplashScreen(version="0.1.0")
    splash.show()
    target = QWidget()

    loop = QEventLoop()
    completed: list[bool] = []

    def _done() -> None:
        completed.append(True)
        loop.quit()

    QTimer.singleShot(500, loop.quit)
    splash.finish(target, min_display_ms=60, on_complete=_done)
    assert target.isVisible() is False
    loop.exec()

    assert completed == [True]
    assert target.isVisible() is True
    assert splash.isVisible() is False
    target.close()


def test_ensure_qt_application_configures_metadata(tmp_path: Path) -> None:
    os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
    config = AppConfig.from_data_dir(tmp_path)
    app = ensure_qt_application(config)
    assert app.applicationName() == config.app_name
    assert app.applicationVersion() == config.version
    assert "#SplashCard" in app.styleSheet()
