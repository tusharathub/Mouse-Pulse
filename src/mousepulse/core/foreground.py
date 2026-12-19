"""Privacy-preserving foreground application name normalization."""

from __future__ import annotations

from pathlib import Path

from mousepulse.core.models import AppIdentity

NO_FOREGROUND_APP = AppIdentity(
    application_name="Desktop / No Foreground Window",
    process_identifier=0,
    executable_name="",
)

DESKTOP_WINDOW_CLASSES = frozenset({"progman", "workerw"})
TASKBAR_WINDOW_CLASSES = frozenset(
    {"shell_traywnd", "shell_secondarytraywnd", "notifyiconoverflowwindow"}
)
EXPLORER_WINDOW_CLASSES = frozenset({"cabinetwclass", "explorewclass"})

_KNOWN_EXECUTABLES: dict[str, str] = {
    "chrome.exe": "Google Chrome",
    "msedge.exe": "Microsoft Edge",
    "firefox.exe": "Mozilla Firefox",
    "brave.exe": "Brave Browser",
    "opera.exe": "Opera",
    "vivaldi.exe": "Vivaldi",
    "arc.exe": "Arc",
    "code.exe": "VS Code",
    "code - insiders.exe": "VS Code Insiders",
    "cursor.exe": "Cursor",
    "devenv.exe": "Visual Studio",
    "pycharm64.exe": "PyCharm",
    "idea64.exe": "IntelliJ IDEA",
    "webstorm64.exe": "WebStorm",
    "sublime_text.exe": "Sublime Text",
    "notepad++.exe": "Notepad++",
    "notepad.exe": "Notepad",
    "winword.exe": "Microsoft Word",
    "excel.exe": "Microsoft Excel",
    "powerpnt.exe": "Microsoft PowerPoint",
    "outlook.exe": "Microsoft Outlook",
    "olk.exe": "Microsoft Outlook",
    "onenote.exe": "Microsoft OneNote",
    "ms-teams.exe": "Microsoft Teams",
    "teams.exe": "Microsoft Teams",
    "slack.exe": "Slack",
    "discord.exe": "Discord",
    "zoom.exe": "Zoom",
    "photoshop.exe": "Adobe Photoshop",
    "illustrator.exe": "Adobe Illustrator",
    "premiere pro.exe": "Adobe Premiere Pro",
    "afterfx.exe": "Adobe After Effects",
    "figma.exe": "Figma",
    "blender.exe": "Blender",
    "windowsterminal.exe": "Windows Terminal",
    "powershell.exe": "PowerShell",
    "pwsh.exe": "PowerShell",
    "cmd.exe": "Command Prompt",
    "taskmgr.exe": "Task Manager",
    "mspaint.exe": "Paint",
    "snippingtool.exe": "Snipping Tool",
    "calc.exe": "Calculator",
    "calculatorapp.exe": "Calculator",
    "systemsettings.exe": "Windows Settings",
    "spotify.exe": "Spotify",
    "vlc.exe": "VLC Media Player",
    "antigravity.exe": "Antigravity",
}


def friendly_app_name(executable_name: str, window_class: str = "") -> str:
    """Resolve a human-readable application name from executable and safe window class.

    Never inspects window titles, URLs, or document contents.
    """
    exe_clean = Path(executable_name).name.strip() if executable_name else ""
    exe_lower = exe_clean.lower()
    cls_lower = window_class.strip().lower()

    if exe_lower == "explorer.exe":
        if cls_lower in DESKTOP_WINDOW_CLASSES:
            return "Windows Desktop"
        if cls_lower in TASKBAR_WINDOW_CLASSES:
            return "Windows Taskbar"
        if cls_lower in EXPLORER_WINDOW_CLASSES:
            return "File Explorer"
        return "File Explorer"

    if exe_lower in _KNOWN_EXECUTABLES:
        return _KNOWN_EXECUTABLES[exe_lower]

    if exe_clean:
        stem = Path(exe_clean).stem
        if stem.islower() or stem.isupper():
            return stem.replace("_", " ").replace("-", " ").title()
        return stem

    if cls_lower in DESKTOP_WINDOW_CLASSES:
        return "Windows Desktop"
    if cls_lower in TASKBAR_WINDOW_CLASSES:
        return "Windows Taskbar"
    return "Unknown Application"
