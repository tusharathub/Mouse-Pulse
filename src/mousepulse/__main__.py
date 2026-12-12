"""Application entry point for MousePulse."""

from __future__ import annotations

import argparse
import logging
import sys
from pathlib import Path

from mousepulse.config import AppConfig, load_settings, save_settings
from mousepulse.logging_setup import setup_logging, shutdown_logging
from mousepulse.storage.database import DatabaseManager
from mousepulse.storage.repository import StatsRepository
from mousepulse.win32.dpi import enable_per_monitor_dpi_awareness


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
    try:
        logger.info("Starting %s v%s", config.app_name, config.version)

        settings = load_settings(config.settings_path)
        if not config.settings_path.exists():
            save_settings(config.settings_path, settings)

        db_manager = DatabaseManager(config.db_path)
        repository = StatsRepository(db_manager)
        applied = repository.initialize()
        if applied:
            logger.info("Applied database migrations: %s", applied)

        from mousepulse.ui.app import run_desktop_app

        return run_desktop_app(
            config=config,
            settings=settings,
            repository=repository,
            dpi_mode=dpi_mode,
        )
    finally:
        shutdown_logging()


if __name__ == "__main__":
    sys.exit(main())
