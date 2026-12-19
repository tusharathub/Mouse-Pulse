# MousePulse

Local-first, privacy-preserving Windows 10/11 system-wide cursor activity tracker and analytics dashboard.

## Privacy Guarantees
- **100% Local-First**: All metrics and settings stay on your Windows user profile. Zero telemetry, zero cloud sync, zero network uploads.
- **No Keylogging / No Screenshots**: Keystrokes, typed text, clipboard contents, screenshots, and window titles/URLs are never recorded.
- **No Raw Coordinate Histories**: Mouse positions are processed in RAM into Euclidean virtual-desktop pixel distances (`d = sqrt((x2 - x1)^2 + (y2 - y1)^2)`) and immediately discarded.
- **Transparent Controls**: Visible system tray indicator, Pause/Resume/Stop controls, CSV export, and one-click **Clear All Stored Data**.

## Local Data & Database Location
By default, MousePulse stores all local data under:
`%LOCALAPPDATA%\MousePulse\`
- `mousepulse.db` — SQLite database (WAL mode) containing `daily_stats`, `hourly_stats`, `application_usage`, `monitor_configurations`, and `schema_migrations`
- `settings.json` — Local preferences (`auto_start_tracking`, `start_with_windows`, `idle_threshold_seconds`, `retention_days`)
- `logs\mousepulse.log` — Rotating diagnostic logs (5 MB × 3 backups)

You can override the data directory for portable use or testing via `--data-dir <path>` or `MOUSEPULSE_DATA_DIR`.

## Setup & Run (Development)
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
pip install -e .
python -m mousepulse
```

Optional CLI flags:
- `--minimized` — Start hidden in the system tray (used by Windows startup)
- `--no-autostart` — Launch UI without automatically starting tracking
- `--data-dir <path>` — Use a custom folder for DB, settings, and logs
- `--debug` — Enable debug logging

## Run Tests
```powershell
.\.venv\Scripts\pytest.exe -v
```

## Packaging & Distribution (Windows 10/11)
Build the standalone Windows `--onedir` application and portable ZIP:
```powershell
.\scripts\build.ps1
```

Outputs in `dist\`:
- `dist\MousePulse\MousePulse.exe` — Standalone Windows executable (no Python installation required)
- `dist\MousePulse-win64-portable.zip` — Shareable portable ZIP archive

### Building the Windows Installer (`.exe` Setup)
1. Install [Inno Setup 6](https://jrsoftware.org/isinfo.php).
2. Run `.\scripts\build.ps1` (or `ISCC.exe packaging\installer.iss` after PyInstaller).
3. Distribute `dist\MousePulse-Setup-0.1.0.exe`.
   - Installs per-user into `%LOCALAPPDATA%\Programs\MousePulse` (no admin UAC prompt required).
   - Optionally registers `HKCU\Software\Microsoft\Windows\CurrentVersion\Run\MousePulse` with `--minimized`.
   - Uninstalling cleanly removes the application files and startup registry entry while preserving `%LOCALAPPDATA%\MousePulse` unless removed manually.
