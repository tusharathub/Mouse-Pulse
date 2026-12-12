"""Logging configuration with rotating file logs and clean handler management."""

from __future__ import annotations

import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path

LOG_FORMAT = "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s"


def setup_logging(log_dir: Path, level: int = logging.INFO) -> logging.Logger:
    """Configure the ``mousepulse`` logger hierarchy with file rotation and console output."""
    log_dir.mkdir(parents=True, exist_ok=True)
    log_file = log_dir / "mousepulse.log"

    logger = logging.getLogger("mousepulse")
    logger.setLevel(level)
    logger.propagate = False

    # Close and clear existing handlers so repeated setup calls (e.g. in tests) stay clean.
    for handler in list(logger.handlers):
        logger.removeHandler(handler)
        handler.close()

    formatter = logging.Formatter(LOG_FORMAT)

    file_handler = RotatingFileHandler(
        log_file,
        maxBytes=5 * 1024 * 1024,
        backupCount=3,
        encoding="utf-8",
    )
    file_handler.setLevel(level)
    file_handler.setFormatter(formatter)

    stream_handler = logging.StreamHandler()
    stream_handler.setLevel(level)
    stream_handler.setFormatter(formatter)

    logger.addHandler(file_handler)
    logger.addHandler(stream_handler)
    return logger


def shutdown_logging() -> None:
    """Flush and close all handlers attached to the ``mousepulse`` logger."""
    logger = logging.getLogger("mousepulse")
    for handler in list(logger.handlers):
        try:
            handler.flush()
        finally:
            logger.removeHandler(handler)
            handler.close()

