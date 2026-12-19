# MousePulse — System Architecture, Engineering Investigation & Development Roadmap

## 1. Purpose & Core Constraints

**MousePulse** is a local-first, privacy-preserving Windows 10/11 desktop application that measures system-wide cursor activity (Euclidean distance in virtual-screen pixels, clicks, scrolls, active/idle mouse time, and foreground application usage) across all Windows applications without browser extensions, keylogging, screenshots, or raw coordinate retention.

### Non-Negotiable Constraints
- **Local-first**: All data stays in a local SQLite database on the user's machine. Zero telemetry or network uploads.
- **Privacy by design**: Never record keystrokes, typed text, clipboard content, screenshots, window titles (by default), or raw cursor movement histories.
- **Primary metric**: Euclidean cursor distance in Windows virtual-desktop physical pixels (`d = sqrt((x2 - x1)^2 + (y2 - y1)^2)`), never converted to cm/m.
- **Reliable engine first**: Input collection, coordinate math, state transitions, and persistence are strictly decoupled from the PySide6 UI.

---

## 2. Engineering Investigation & Key Decisions (Pre-Implementation)

### 2.1 Mouse Input API: `WH_MOUSE_LL` vs. Raw Input (`WM_INPUT`) vs. Polling

| Requirement | `GetCursorPos` Polling | Raw Input (`WM_INPUT` + `RIDEV_INPUTSINK`) | Low-Level Hook (`WH_MOUSE_LL`) |
| :--- | :--- | :--- | :--- |
| Global capture (no focus needed) | Yes | Yes (with `RIDEV_INPUTSINK`) | Yes |
| Exact virtual-screen pixel `(x, y)` | Yes (at poll instant only) | **No** (relative HID mickeys for mice; `0..65535` normalized for absolute devices; ignores pointer acceleration) | **Yes** (`MSLLHOOKSTRUCT.pt` in virtual-screen coords) |
| Left/Right/Middle clicks + Wheel | Requires extra `GetAsyncKeyState` polling (misses fast clicks, no wheel delta) | Yes (`usButtonFlags`, `usButtonData`) | Yes (`WM_LBUTTONDOWN`, `WM_RBUTTONDOWN`, `WM_MBUTTONDOWN`, `WM_MOUSEWHEEL`, `WM_MOUSEHWHEEL`, `mouseData`) |
| Risk of input lag / OS timeout | None | None (async message) | **High if callback blocks** (`LowLevelHooksTimeout` silently unhooks or causes cursor stutter) |
| UAC / Elevated Window Visibility (UIPI) | Blocked over elevated apps unless elevated | Blocked over elevated apps unless elevated | Blocked over elevated apps unless elevated |

**Decision**:
- Define an abstract `MouseInputBackend` interface so the tracking engine is decoupled from the Win32 mechanism.
- **Primary Backend (`LowLevelMouseHookBackend`)**: Use `SetWindowsHookExW(WH_MOUSE_LL, ...)` on a dedicated Win32 message-pump thread.
  - Why: It is the only non-polling Windows API that delivers exact OS-accelerated **virtual-desktop pixel coordinates `(x, y)`** alongside button-down and scroll events across all desktop apps.
  - **Strict Callback Rule**: The `WH_MOUSE_LL` callback must perform **zero** I/O, **zero** locking, and **zero** `OpenProcess` calls. It only reads `(msg, pt.x, pt.y, mouseData, flags, time)` into an immutable tuple/struct, pushes it onto a C-backed thread-safe `queue.SimpleQueue`, and immediately returns `CallNextHookEx`.
  - **Event Filtering**: Track `LLMHF_INJECTED` / `LLMHF_LOWER_IL_INJECTED` flags so synthetic/injected cursor warps (e.g., accessibility tools or automation scripts) can be counted or ignored cleanly without corrupting human distance metrics.
  - **Watchdog**: Monitor hook thread liveness; if an unexpected hook drop or sleep/wake interruption occurs, re-install the hook and reset `prev_pos` so no artificial jump is counted.
- **Secondary / Optional Supplemental Backend (`RawInputBackend`)**: Can be added behind `MouseInputBackend` if a future non-hook fallback is needed for environments with strict hook policies.

### 2.2 DPI Awareness & Multi-Monitor Virtual Coordinates
Verified on the target Windows 11 environment (`Windows-11-10.0.26300`):
- Without DPI awareness, `GetSystemMetrics(SM_CXVIRTUALSCREEN / SM_CYVIRTUALSCREEN)` returned virtualized logical dimensions (`1493 x 933` at 150% scaling), while physical resolution is `2240 x 1400`.
- Calling `SetProcessDpiAwarenessContext(DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2)` (`-4`) switched virtual screen metrics to true physical pixels (`2240 x 1400`) and `GetCursorPos` returned `(1668, 352)`.

**Decision**:
- Set `DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2` (`-4`) at process startup **before** initializing `QApplication` or any Win32 windows, and also set `SetThreadDpiAwarenessContext(-4)` on the dedicated input hook thread.
- Never assume the virtual desktop origin is `(0, 0)`. Monitors positioned left of or above the primary monitor produce negative `x` and `y` coordinates.
- Distinguish **virtual-screen coordinate pixels** from **physical distance**: across mixed-DPI monitors (e.g., 1080p 24" at 100% + 4K 14" at 200%), 1 pixel in virtual coordinate space represents a screen pixel, not a constant physical millimetre length.

### 2.3 Preventing Artificial Distance Jumps
Distance calculation resets its anchor (`previous_position = None`) on every discontinuity boundary so the next coordinate establishes a fresh baseline without adding a fake jump:
1. Tracking start or resume from Pause.
2. Monitor topology / resolution / DPI change (`WM_DISPLAYCHANGE`, `WM_DPICHANGED`, or changed monitor signature).
3. Windows power suspend/resume (`WM_POWERBROADCAST`: `PBT_APMSUSPEND`, `PBT_APMRESUMEAUTOMATIC`, `PBT_APMRESUMESUSPEND`).
4. Windows session lock/unlock (`WTSRegisterSessionNotification` -> `WM_WTSSESSION_CHANGE`: `WTS_SESSION_LOCK`, `WTS_SESSION_UNLOCK`).
5. Hook re-initialization or long event gap recovery.

### 2.4 Foreground Application Association
- Sample foreground window state on a lightweight timer (e.g., every 250–500 ms) and/or via `SetWinEventHook(EVENT_SYSTEM_FOREGROUND, ...)` on a separate non-hook thread.
- Resolution flow:
  1. `GetForegroundWindow()` -> `hwnd`.
  2. `GetWindowThreadProcessId(hwnd, &pid)` -> `pid`.
  3. Cache `(hwnd, pid) -> AppInfo` briefly to avoid repeated kernel handle churn.
  4. `OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, pid)` + `QueryFullProcessImageNameW()` -> executable path/name.
  5. **Elevated process fallback**: If `OpenProcess` fails with `ERROR_ACCESS_DENIED (5)` (e.g., Task Manager or Admin PowerShell), query `CreateToolhelp32Snapshot(TH32CS_SNAPPROCESS)` to obtain the `.exe` name without requiring elevated privileges, or fall back to `"Elevated Process"`.
  6. **Windows Shell disambiguation**: Inspect window class name (`GetClassNameW` — safe, non-sensitive): distinguish `Progman` / `WorkerW` (`"Windows Desktop"`) from `CabinetWClass` (`"File Explorer"`) even though both belong to `explorer.exe`.
  7. **UWP apps (`ApplicationFrameHost.exe`)**: Optionally inspect child window process IDs to attribute UWP apps (Calculator, Settings, etc.) to their actual host executable rather than `ApplicationFrameHost.exe`.
  8. **Privacy**: Never call `GetWindowTextW` by default, so document names, tabs, and URLs are never collected.
- **Foreground duration vs. Mouse-active duration**:
  - `foreground_duration_seconds`: accumulates while the app is foreground (tracking active, screen unlocked, system awake).
  - `active_mouse_duration_seconds`: accumulates only while both the app is foreground AND the activity engine is in `ACTIVE` state.

### 2.5 Persistence & Crash Recovery
- **SQLite configuration**:
  - `PRAGMA journal_mode = WAL;`
  - `PRAGMA synchronous = NORMAL;`
  - `PRAGMA foreign_keys = ON;`
  - `PRAGMA busy_timeout = 5000;`
- **In-memory buffering + batched transactions**:
  - Raw mouse events are drained from `SimpleQueue` by the processing worker into an in-memory `PendingMetricsBuffer` (daily totals, hourly bucket, per-app usage deltas).
  - Flushed atomically (`BEGIN IMMEDIATE ... COMMIT`) every **10 seconds** (or when buffered events >= 500), and immediately on pause, lock, suspend, or app exit.
  - Maximum data loss window on sudden hard power-off / kill: <= 10 seconds of aggregate counters.
- **Database location**: `%LOCALAPPDATA%\MousePulse\mousepulse.db` (configurable via CLI/env for testing and portable mode).
- **Schema migrations**: Explicit `schema_migrations` table with numbered SQL/Python migrations applied transactionally on startup.

---

## 3. Project Folder Structure

```text
cursor/
├── pyproject.toml
├── requirements.txt
├── README.md
├── docs/
│   └── ARCHITECTURE.md
├── src/
│   └── mousepulse/
│       ├── __init__.py
│       ├── __main__.py                  # Entry point (DPI setup -> logging -> DI -> UI/Service)
│       ├── config.py                    # AppConfig, paths (%LOCALAPPDATA%), runtime settings
│       ├── logging_setup.py             # Rotating file + console logging
│       ├── win32/                       # Windows-only ctypes/Win32 bindings & monitors
│       │   ├── __init__.py
│       │   ├── dpi.py                   # Per-Monitor V2 DPI awareness helpers
│       │   ├── monitors.py              # EnumDisplayMonitors, GetMonitorInfoW, EnumDisplaySettingsW
│       │   ├── mouse_hook.py            # WH_MOUSE_LL dedicated thread & LowLevelMouseHookBackend
│       │   ├── foreground.py            # Foreground window, exe resolution, Shell/UWP handling
│       │   └── power_events.py          # Hidden message window for display, power & session events
│       ├── core/                        # Platform-agnostic domain logic (fully unit-testable)
│       │   ├── __init__.py
│       │   ├── models.py                # RawMouseEvent, MonitorInfo, AppIdentity, ActivityState, Stats DTOs
│       │   ├── distance.py              # DistanceCalculator (Euclidean px, anchor reset on discontinuities)
│       │   ├── activity.py              # ActivityStateMachine (ACTIVE / IDLE / PAUSED / LOCKED / SLEEP)
│       │   ├── aggregator.py            # EventProcessor & PendingMetricsBuffer (daily, hourly, app buckets)
│       │   └── service.py               # TrackingCoordinator (connects input, foreground, power, aggregator, storage)
│       ├── storage/                     # SQLite persistence & migrations
│       │   ├── __init__.py
│       │   ├── database.py              # Connection factory, WAL config, transaction helpers
│       │   ├── migrations.py            # schema_migrations runner & versioned SQL
│       │   └── repository.py            # Atomic batch flush, daily/weekly/monthly queries, CSV export, purge
│       └── ui/                          # PySide6 desktop GUI & system tray
│           ├── __init__.py
│           ├── app.py                   # QApplication setup, QTimer/signal bridge to TrackingCoordinator
│           ├── main_window.py           # Navigation shell, live status header, pause/resume controls
│           ├── pages/
│           │   ├── dashboard_page.py    # Today's KPIs (distance, L/R/M clicks, active/idle, top app)
│           │   ├── charts_page.py       # Hourly activity/click charts, daily trends (PyQtGraph)
│           │   ├── apps_page.py         # Application foreground vs mouse-active breakdown
│           │   ├── history_page.py      # Daily / weekly / monthly reports & comparisons
│           │   └── settings_page.py     # Auto-start, idle threshold, retention, CSV export, clear data
│           └── tray.py                  # System tray icon, status indicator, quick Pause/Resume/Open/Quit
└── tests/
    ├── unit/
    │   ├── test_distance.py
    │   ├── test_activity.py
    │   ├── test_aggregator.py
    │   ├── test_monitors_logic.py
    │   └── test_repository.py
    └── integration/
        ├── test_tracking_pipeline.py
        └── test_win32_smoke.py          # Real Windows API smoke tests (skipped/guarded in restricted sandboxes)
```

---

## 4. Module Interfaces & Contracts

### 4.1 `core.models`
- `MouseEventType` (Enum): `MOVE`, `LEFT_DOWN`, `RIGHT_DOWN`, `MIDDLE_DOWN`, `WHEEL_V`, `WHEEL_H`
- `RawMouseEvent` (frozen dataclass): `timestamp_ms: int`, `event_type: MouseEventType`, `x: int`, `y: int`, `wheel_delta: int = 0`, `injected: bool = False`
- `MonitorInfo` (frozen dataclass): `identifier: str`, `left: int`, `top: int`, `right: int`, `bottom: int`, `width: int`, `height: int`, `is_primary: bool`, `scale_percent: int | None`
- `AppIdentity` (frozen dataclass): `app_name: str`, `exe_name: str`, `pid: int`
- `TrackingState` (Enum): `RUNNING`, `PAUSED`, `STOPPED`
- `ActivityState` (Enum): `ACTIVE`, `IDLE`, `PAUSED`, `SUSPENDED`
- `MetricsDelta`: accumulated deltas for `(date, hour)` and `(date, app_name, pid)` ready for atomic SQLite upsert.

### 4.2 `MouseInputBackend` (Protocol / ABC)
- `start(event_queue: queue.SimpleQueue[RawMouseEvent]) -> None`
- `stop() -> None`
- `is_healthy() -> bool`

### 4.3 `MonitorProvider` (Protocol / ABC)
- `get_monitors() -> list[MonitorInfo]`
- `get_topology_signature() -> tuple` (used to detect monitor connect/disconnect/resolution/position shifts)

### 4.4 `ForegroundAppProvider` (Protocol / ABC)
- `get_foreground_app() -> AppIdentity`

### 4.5 `StatsRepository`
- `initialize() -> None` (runs migrations)
- `flush_delta(delta: MetricsDelta) -> None` (single transaction upsert into `daily_stats`, `hourly_stats`, `application_usage`)
- `record_monitor_configuration(monitors: list[MonitorInfo], detected_at: str) -> None`
- `get_daily_summary(day: date) -> DailyStats`
- `get_hourly_stats(day: date) -> list[HourlyStats]`
- `get_application_usage(start_date: date, end_date: date) -> list[AppUsageStats]`
- `get_range_summary(start_date: date, end_date: date) -> list[DailyStats]`
- `export_csv(output_dir: Path) -> list[Path]`
- `clear_all_data() -> None`
- `apply_retention(retention_days: int) -> int`

---

## 5. Windows API Limitations & Risks

1. **UAC / UIPI Elevation Boundary**: A standard-privilege MousePulse process cannot receive `WH_MOUSE_LL` or `WM_INPUT` events while an elevated window (e.g., Task Manager, elevated Installer) is focused, nor can `OpenProcess` query its path.
   - *Mitigation*: Document transparently; use `CreateToolhelp32Snapshot` fallback for exe name when foreground PID is elevated; never require running MousePulse as Admin by default.
2. **Secure Desktop (UAC prompts / Lock screen)**: Windows isolates the Winlogon/UAC desktop; hooks receive no events and transition through lock/unlock.
   - *Mitigation*: Listen to `WM_WTSSESSION_CHANGE` (`WTS_SESSION_LOCK`/`UNLOCK`) to pause active timers and reset `prev_pos`.
3. **Hook Timeout (`LowLevelHooksTimeout`)**: Any blocking work inside `WH_MOUSE_LL` degrades OS pointer responsiveness or triggers silent hook removal.
   - *Mitigation*: Callback does strictly O(1) push to `SimpleQueue` + `CallNextHookEx`. Zero I/O, zero subprocesses, zero heavy allocations.
4. **DPI Virtualization Mismatch**: Without `DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2`, coordinates are scaled down on high-DPI monitors.
   - *Mitigation*: Enforce Per-Monitor V2 at process entry and on the hook thread; assert DPI awareness in startup diagnostics.
5. **High-Frequency Mice (1000Hz–8000Hz polling)**: High event volume could cause CPU or UI lag.
   - *Mitigation*: Drain queue in batches on a worker thread (e.g., every 50–100 ms); UI polls snapshot counters at 1–2 Hz only when the window is visible.
6. **Python 3.14 Wheel Availability**: The local environment runs Python 3.14.5; `PySide6`, `pyqtgraph`, `pywin32`, and `PyInstaller` wheel compatibility with `cp314` must be verified during Phase 1 setup (using `ctypes` directly for Win32 APIs minimizes `pywin32` dependency risk).
7. **Antivirus False Positives**: `WH_MOUSE_LL` + PyInstaller single-file executables can trigger heuristic warnings.
   - *Mitigation*: Prefer `--onedir` installer layout (faster startup, fewer AV flags), clear app metadata/manifest, and transparent open architecture.

---

## 6. Development Roadmap & Acceptance Criteria

### Phase 1: Project Foundation
- **Tasks**: Package layout (`pyproject.toml`, `src/mousepulse`), logging setup, `AppConfig` + settings persistence, SQLite database + WAL + migration runner (`schema_migrations`, `daily_stats`, `application_usage`, `hourly_stats`, `monitor_configurations`), basic `PySide6` main window shell with status bar and DB health check.
- **Acceptance Criteria**: App launches cleanly on Windows, creates `%LOCALAPPDATA%\MousePulse\mousepulse.db`, runs migrations idempotently, passes unit tests for config, logging, and SQLite migrations/repository CRUD.

### Phase 2: System-Wide Cursor Tracking
- **Tasks**: `dpi.py` (Per-Monitor V2), `LowLevelMouseHookBackend` (`WH_MOUSE_LL` on isolated thread), `DistanceCalculator` (Euclidean px with negative-coord support and discontinuity anchor resets), `PendingMetricsBuffer` + periodic atomic flush, Start/Pause/Resume UI controls + live counters.
- **Acceptance Criteria**: Moving and clicking across Notepad, Explorer, VS Code, and browsers updates pixel distance and L/R/M click + scroll counts accurately; pausing stops collection and resetting anchor prevents jump artifacts on resume; unit & pipeline tests pass.

### Phase 3: Multi-Monitor Support
- **Tasks**: `monitors.py` (`EnumDisplayMonitors`, `GetMonitorInfoW`, `EnumDisplaySettingsW`), `power_events.py` listener for `WM_DISPLAYCHANGE` / `WM_DPICHANGED`, topology change detection -> `monitor_configurations` persistence + `DistanceCalculator` anchor reset.
- **Acceptance Criteria**: Correctly enumerates negative coordinates, multi-resolution, and mixed-DPI monitors; changing resolution or connecting/disconnecting a display logs the new topology and resets `prev_pos` without artificial distance spikes.

### Phase 4: Activity & Idle Analytics
- **Tasks**: `ActivityStateMachine` (configurable idle threshold, default 60s), active vs. idle time accounting, midnight rollover splitting across dates/hours, hourly bucket tracking (`hourly_stats`), sleep/wake (`WM_POWERBROADCAST`) and lock/unlock (`WM_WTSSESSION_CHANGE`) integration.
- **Acceptance Criteria**: Active mouse time stops incrementing after idle threshold without movement; idle time accumulates while awake and unlocked; sleep/lock periods are excluded and reset anchors; daily/hourly totals reconcile exactly.

### Phase 5: Application Usage Tracking
- **Tasks**: `foreground.py` (`GetForegroundWindow`, `GetWindowThreadProcessId`, `QueryFullProcessImageNameW`, snapshot fallback for elevated PIDs, Shell Desktop vs File Explorer class handling, UWP host resolution), associate foreground duration & mouse-active duration per app in `application_usage`.
- **Acceptance Criteria**: Switching between Chrome, VS Code, Explorer, Desktop, and minimized/locked states attributes foreground time and mouse-active time accurately without reading window titles.

### Phase 6: Analytics Dashboard
- **Tasks**: Build full `PySide6` + `PyQtGraph` views: Dashboard KPIs, Hourly Activity & Click Charts, Application Analytics breakdown, History (Daily / Weekly / Monthly reports), Settings (idle threshold, retention, CSV export, clear all data with confirmation).
- **Acceptance Criteria**: All metrics, charts, date-range queries, CSV export, and data wipe work smoothly with real and seeded multi-month datasets.

### Phase 7: Background Operation & Windows Integration
- **Tasks**: `QSystemTrayIcon` with visible tracking state, minimize-to-tray, safe shutdown flush, Windows startup registry (`HKCU\Software\Microsoft\Windows\CurrentVersion\Run`) toggle, sleep/wake & session resilience, CPU/RAM profiling.
- **Acceptance Criteria**: Closing window minimizes to tray; quitting flushes all pending deltas; Windows startup toggle creates/removes valid registry entry; idle CPU remains near 0% and memory stays bounded over multi-hour runs.

### Phase 8: Testing & Optimization
- **Tasks**: Comprehensive test matrix (single/dual monitor, mixed DPI, negative coordinates, 1000Hz burst input, long sessions, midnight boundary, sleep/wake, DB crash recovery/WAL integrity, high-volume benchmarks).
- **Acceptance Criteria**: All automated unit/integration tests pass; stress tests confirm bounded memory and sub-1% average CPU under continuous input.

### Phase 9: Packaging & Distribution
- **Tasks**: PyInstaller spec (`--onedir`), app icon & Windows DPI manifest, Inno Setup / MSIX-ready installer script, clean install/uninstall/startup verification, user documentation of local DB path & privacy guarantees.
- **Acceptance Criteria**: Clean install on Windows 10/11 launches MousePulse, initializes DB in `%LOCALAPPDATA%\MousePulse`, persists settings across restarts, and cleanly uninstalls.
