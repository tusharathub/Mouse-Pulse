# CursorTrack

Local-first, privacy-preserving Windows 10/11 system-wide cursor activity tracker and analytics dashboard.

## Local Data Location
All metrics and settings stay on your machine under:
`%LOCALAPPDATA%\CursorTrack\`
- `cursortrack.db` — SQLite database (WAL mode) storing aggregated daily, hourly, application, and monitor statistics
- `settings.json` — Local preferences
- `logs\cursortrack.log` — Rotating diagnostic logs

## Setup & Run (Development)
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
pip install -e .
python -m cursortrack
```

## Run Tests
```powershell
.\.venv\Scripts\pytest.exe
```
