"""Application entry point for MousePulse."""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

from mousepulse.config import AppConfig, load_settings, save_settings
from mousepulse.core.monitors import MonitorManager
from mousepulse.core.service import TrackingService
from mousepulse.logging_setup import setup_logging, shutdown_logging
from mousepulse.storage.database import DatabaseManager
from mousepulse.storage.repository import StatsRepository
from mousepulse.win32.dpi import enable_per_monitor_dpi_awareness
from mousepulse.win32.foreground import Win32ForegroundAppProvider
from mousepulse.win32.monitors import Win32MonitorProvider
from mousepulse.win32.mouse_hook import LowLevelMouseHookBackend
from mousepulse.win32.power_events import Win32SystemEventMonitor


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="mousepulse",
        description="MousePulse — Local-first Windows cursor activity tracker.",
    )
    parser.add_argument(
        "--data-dir",
        type=Path,
        default=None,
        help="Override local data directory (defaults to %%LOCALAPPDATA%%\\MousePulse).",
    )
    parser.add_argument(
        "--debug",
        action="store_true",
        help="Enable debug logging.",
    )
    parser.add_argument(
        "--no-autostart",
        action="store_true",
        help="Launch UI without automatically starting global mouse tracking.",
    )
    parser.add_argument(
        "--minimized",
        action="store_true",
        help="Start hidden in the system tray (used by Windows startup).",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    # Must be called before creating QApplication or Win32 windows.
    dpi_mode = enable_per_monitor_dpi_awareness()

    args = parse_args(argv)
    config = AppConfig.from_data_dir(args.data_dir)
    config.ensure_directories()

    logger = setup_logging(
        config.log_dir,
        level=logging.DEBUG if args.debug else logging.INFO,
    )
    tracking_service: TrackingService | None = None
    splash = None
    try:
        logger.info("Starting %s v%s", config.app_name, config.version)

        if not args.minimized:
            from mousepulse.ui.app import ensure_qt_application
            from mousepulse.ui.splash import SplashScreen

            ensure_qt_application(config)
            splash = SplashScreen(version=config.version)
            splash.show()
            splash.set_progress(15, "Loading preferences...")

        settings = load_settings(config.settings_path)
        if not config.settings_path.exists():
            save_settings(config.settings_path, settings)
        if args.no_autostart:
            settings.auto_start_tracking = False

        if splash is not None:
            splash.set_progress(35, "Initializing local SQLite database...")

        db_manager = DatabaseManager(config.db_path)
        repository = StatsRepository(db_manager)
        applied = repository.initialize()
        if applied:
            logger.info("Applied database migrations: %s", applied)

        if settings.retention_days > 0:
            pruned = repository.apply_retention(settings.retention_days)
            if pruned:
                logger.info("Pruned %d expired record(s) older than %d days", pruned, settings.retention_days)

        if splash is not None:
            splash.set_progress(60, "Detecting display monitors...")

        monitor_manager = MonitorManager(
            provider=Win32MonitorProvider(),
            repository=repository,
        )
        monitor_manager.refresh()

        if splash is not None:
            splash.set_progress(80, "Starting tracking engine...")

        tracking_service = TrackingService(
            backend=LowLevelMouseHookBackend(),
            repository=repository,
            monitor_manager=monitor_manager,
            foreground_provider=Win32ForegroundAppProvider(),
            idle_threshold_seconds=settings.idle_threshold_seconds,
            flush_interval_seconds=config.flush_interval_seconds,
            flush_event_threshold=config.flush_event_threshold,
        )
        system_event_monitor = Win32SystemEventMonitor(
            on_display_change=tracking_service.handle_display_change,
            on_power_suspend=tracking_service.handle_power_suspend,
            on_power_resume=tracking_service.handle_power_resume,
            on_session_lock=tracking_service.handle_session_lock,
            on_session_unlock=tracking_service.handle_session_unlock,
            on_system_shutdown=tracking_service.stop,
        )
        tracking_service.attach_system_event_monitor(system_event_monitor)

        from mousepulse.ui.app import run_desktop_app

        return run_desktop_app(
            config=config,
            settings=settings,
            repository=repository,
            dpi_mode=dpi_mode,
            tracking_service=tracking_service,
            start_minimized=args.minimized,
            splash=splash,
        )
    finally:
        if splash is not None and splash.isVisible():
            splash.close()
        if tracking_service is not None:
            tracking_service.stop()
        shutdown_logging()


if __name__ == "__main__":
    sys.exit(main())
