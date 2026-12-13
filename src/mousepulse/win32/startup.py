"""Windows auto-start registry integration (HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\Run)."""

from __future__ import annotations

import logging
import sys
from pathlib import Path

logger = logging.getLogger("mousepulse.win32.startup")

RUN_SUBKEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
APP_VALUE_NAME = "MousePulse"


def build_startup_command(
    executable: str | None = None,
    *,
    frozen: bool | None = None,
    minimized: bool = True,
) -> str:
    """Build the command line registered under Windows Run startup."""
    exe_path = Path(executable or sys.executable)
    is_frozen = getattr(sys, "frozen", False) if frozen is None else frozen
    min_flag = " --minimized" if minimized else ""

    if is_frozen:
        return f'"{exe_path}"{min_flag}'

    # Prefer pythonw.exe alongside python.exe so background startup has no console window.
    if exe_path.name.lower() == "python.exe":
        pythonw = exe_path.with_name("pythonw.exe")
        if pythonw.exists():
            exe_path = pythonw

    return f'"{exe_path}" -m mousepulse{min_flag}'


def is_windows_startup_enabled(
    value_name: str = APP_VALUE_NAME,
    subkey: str = RUN_SUBKEY,
) -> bool:
    """Return True if the MousePulse startup registry entry exists."""
    if sys.platform != "win32":
        return False

    import winreg

    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, subkey, 0, winreg.KEY_READ) as key:
            val, _ = winreg.QueryValueEx(key, value_name)
            return bool(str(val).strip())
    except FileNotFoundError:
        return False
    except OSError as exc:
        logger.warning("Failed to query startup registry entry: %s", exc)
        return False


def set_windows_startup(
    enabled: bool,
    *,
    command: str | None = None,
    value_name: str = APP_VALUE_NAME,
    subkey: str = RUN_SUBKEY,
) -> None:
    """Enable or disable MousePulse auto-start in HKCU Run registry key."""
    if sys.platform != "win32":
        raise RuntimeError("Windows startup registry integration requires Windows.")

    import winreg

    if enabled:
        cmd = command or build_startup_command()
        with winreg.CreateKeyEx(
            winreg.HKEY_CURRENT_USER,
            subkey,
            0,
            winreg.KEY_SET_VALUE,
        ) as key:
            winreg.SetValueEx(key, value_name, 0, winreg.REG_SZ, cmd)
        logger.info("Enabled Windows startup entry (%s = %s)", value_name, cmd)
        return

    try:
        with winreg.OpenKey(
            winreg.HKEY_CURRENT_USER,
            subkey,
            0,
            winreg.KEY_SET_VALUE,
        ) as key:
            winreg.DeleteValue(key, value_name)
        logger.info("Removed Windows startup entry (%s)", value_name)
    except FileNotFoundError:
        pass
