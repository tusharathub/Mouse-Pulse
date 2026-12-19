"""Unit tests for configuration, settings persistence, and logging setup."""

from __future__ import annotations

import logging
from pathlib import Path

from mousepulse.config import AppConfig, UserSettings, load_settings, save_settings
from mousepulse.logging_setup import setup_logging


def test_app_config_from_data_dir(tmp_path: Path) -> None:
    cfg = AppConfig.from_data_dir(tmp_path / "custom_data")
    cfg.ensure_directories()

    assert cfg.data_dir.exists()
    assert cfg.log_dir.exists()
    assert cfg.db_path == cfg.data_dir / "mousepulse.db"
    assert cfg.settings_path == cfg.data_dir / "settings.json"


def test_settings_roundtrip_and_normalization(tmp_path: Path) -> None:
    settings_path = tmp_path / "settings.json"

    # Missing file falls back to defaults.
    default = load_settings(settings_path)
    assert default == UserSettings()

    # Extreme values are clamped cleanly.
    custom = UserSettings(
        auto_start_tracking=False,
        start_with_windows=True,
        idle_threshold_seconds=1,
        retention_days=99999,
    )
    save_settings(settings_path, custom)
    loaded = load_settings(settings_path)

    assert loaded.auto_start_tracking is False
    assert loaded.start_with_windows is True
    assert loaded.idle_threshold_seconds == 5
    assert loaded.retention_days == 3650


def test_corrupt_settings_falls_back_to_defaults(tmp_path: Path) -> None:
    settings_path = tmp_path / "settings.json"
    settings_path.write_text("{not valid json", encoding="utf-8")

    loaded = load_settings(settings_path)
    assert loaded == UserSettings()


def test_setup_logging_creates_file_without_duplicate_handlers(tmp_path: Path) -> None:
    log_dir = tmp_path / "logs"
    logger = setup_logging(log_dir, level=logging.INFO)
    assert len(logger.handlers) == 2

    # Calling setup_logging again must replace handlers rather than duplicating them.
    logger = setup_logging(log_dir, level=logging.DEBUG)
    assert len(logger.handlers) == 2

    logger.info("Phase 1 test log entry")
    for handler in logger.handlers:
        handler.flush()
    assert (log_dir / "mousepulse.log").exists()

    # Clean up handlers so tmp_path teardown on Windows does not hold open file handles.
    for handler in list(logger.handlers):
        logger.removeHandler(handler)
        handler.close()
