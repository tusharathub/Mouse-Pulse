"""Application configuration and user settings persistence."""

from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass
from pathlib import Path


def default_data_dir() -> Path:
    """Return the default per-user local data directory for MousePulse."""
    override = os.environ.get("MOUSEPULSE_DATA_DIR")
    if override:
        return Path(override).expanduser().resolve()

    local_app_data = os.environ.get("LOCALAPPDATA")
    if local_app_data:
        return Path(local_app_data) / "MousePulse"

    return Path.home() / "AppData" / "Local" / "MousePulse"


@dataclass
class UserSettings:
    """User-configurable runtime preferences persisted to JSON."""

    auto_start_tracking: bool = True
    start_with_windows: bool = False
    idle_threshold_seconds: int = 60
    retention_days: int = 365

    def normalized(self) -> UserSettings:
        """Return a clamped copy ensuring invariants hold."""
        return UserSettings(
            auto_start_tracking=bool(self.auto_start_tracking),
            start_with_windows=bool(self.start_with_windows),
            idle_threshold_seconds=max(5, min(3600, int(self.idle_threshold_seconds))),
            retention_days=max(0, min(3650, int(self.retention_days))),
        )


@dataclass(frozen=True)
class AppConfig:
    """Resolved application paths and engine tuning parameters."""

    app_name: str
    version: str
    data_dir: Path
    db_path: Path
    log_dir: Path
    settings_path: Path
    flush_interval_seconds: float = 10.0
    flush_event_threshold: int = 500

    @classmethod
    def from_data_dir(cls, data_dir: Path | None = None) -> AppConfig:
        """Build an AppConfig rooted at ``data_dir`` (or the platform default)."""
        root = (data_dir or default_data_dir()).expanduser().resolve()
        return cls(
            app_name="MousePulse",
            version="0.1.0",
            data_dir=root,
            db_path=root / "mousepulse.db",
            log_dir=root / "logs",
            settings_path=root / "settings.json",
        )

    def ensure_directories(self) -> None:
        """Create required local storage and logging directories."""
        self.data_dir.mkdir(parents=True, exist_ok=True)
        self.log_dir.mkdir(parents=True, exist_ok=True)


def load_settings(settings_path: Path) -> UserSettings:
    """Load settings from JSON, falling back cleanly to defaults if missing or invalid."""
    if not settings_path.exists():
        return UserSettings()
    try:
        raw = json.loads(settings_path.read_text(encoding="utf-8"))
        if not isinstance(raw, dict):
            return UserSettings()
        defaults = asdict(UserSettings())
        merged = {key: raw.get(key, val) for key, val in defaults.items()}
        return UserSettings(**merged).normalized()
    except (OSError, ValueError, TypeError):
        return UserSettings()


def save_settings(settings_path: Path, settings: UserSettings) -> None:
    """Atomically write user settings to JSON."""
    normalized = settings.normalized()
    settings_path.parent.mkdir(parents=True, exist_ok=True)
    tmp_path = settings_path.with_suffix(".json.tmp")
    tmp_path.write_text(
        json.dumps(asdict(normalized), indent=2, sort_keys=True),
        encoding="utf-8",
    )
    os.replace(tmp_path, settings_path)
