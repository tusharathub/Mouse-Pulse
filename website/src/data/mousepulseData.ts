export const REPO_URL = "https://github.com/tusharathub/Mouse-Pulse";
export const RELEASES_URL = `${REPO_URL}/releases`;
export const INSTALLER_URL = `${REPO_URL}/releases/latest/download/MousePulse-Setup-0.1.0.exe`;
export const PORTABLE_URL = `${REPO_URL}/releases/latest/download/MousePulse-win64-portable.zip`;

export interface AppScreenView {
  id: string;
  index: string;
  tabLabel: string;
  title: string;
  screenshot: string;
  alt: string;
  description: string;
  details: string[];
}

export const APP_VIEWS: AppScreenView[] = [
  {
    id: "dashboard",
    index: "FIG. 01",
    tabLabel: "01 / Dashboard",
    title: "Live Telemetry & Daily Summary",
    screenshot: "screenshots/dashboard.png",
    alt: "MousePulse desktop Dashboard showing daily cursor distance in pixels, click breakdown, active vs. idle time, hourly bar chart, and top foreground applications",
    description:
      "Immediate daily telemetry across virtual-desktop pixels, click totals, mouse-active vs. awake idle duration, hourly cadence, and active application share.",
    details: [
      "Primary metric in virtual-screen Euclidean pixels",
      "Left, right, middle clicks & scroll wheel count",
      "Live system diagnostics: display count, DPI mode & SQLite WAL status",
      "Instant Pause, Resume & Stop tracking dock",
    ],
  },
  {
    id: "charts",
    index: "FIG. 02",
    tabLabel: "02 / Activity Charts",
    title: "Hourly Cadence & Multi-Day Trends",
    screenshot: "screenshots/charts.png",
    alt: "MousePulse Activity Charts view displaying hourly cursor distance, hourly click activity, and 7-day cursor distance trend",
    description:
      "PyQtGraph visualizations comparing hourly pixel travel, hourly click volume, and multi-day cursor distance trends across 7, 14, or 30 days.",
    details: [
      "Per-hour distance and click distribution (00:00 – 23:00)",
      "Configurable date picker & trend window selector",
      "Zero external web views — rendered natively via PyQtGraph",
    ],
  },
  {
    id: "applications",
    index: "FIG. 03",
    tabLabel: "03 / Applications",
    title: "Foreground vs. Mouse-Active Usage",
    screenshot: "screenshots/applications.png",
    alt: "MousePulse Applications view comparing foreground minutes against mouse-active minutes per Windows executable",
    description:
      "Separates total foreground window time from actual mouse-active duration per executable, showing exactly how pointer activity distributes across tools.",
    details: [
      "Tracks application & executable name only (PID + .exe)",
      "Separates Windows Desktop from File Explorer cleanly",
      "Never records document titles, tabs, or browser URLs",
    ],
  },
  {
    id: "history",
    index: "FIG. 04",
    tabLabel: "04 / History",
    title: "Daily, Weekly & Monthly Reports",
    screenshot: "screenshots/history.png",
    alt: "MousePulse History view showing daily report bar chart and tabular cursor metrics",
    description:
      "Inspect historical totals across daily, weekly, and monthly rollups directly from the local SQLite database, ready for CSV export anytime.",
    details: [
      "Daily, weekly, and monthly aggregation switches",
      "Full click breakdown (L / R / M), scrolls & move event counts",
      "Export all tables to CSV or clear stored data in Settings",
    ],
  },
];

export interface CapabilityItem {
  num: string;
  title: string;
  description: string;
  spec: string;
}

export const CAPABILITIES: CapabilityItem[] = [
  {
    num: "01",
    title: "Virtual Desktop Pixel Math",
    description:
      "Measures consecutive pointer travel using Euclidean distance across Windows virtual desktop coordinates, supporting monitors placed left or above primary with negative X/Y offsets.",
    spec: "d = sqrt((x2-x1)^2 + (y2-y1)^2)",
  },
  {
    num: "02",
    title: "Multi-Monitor & Jump-Reset Guard",
    description:
      "Initializes Per-Monitor V2 DPI awareness before window creation and resets movement anchors across tracking pauses, display topology changes, Windows sleep/wake, and session lock/unlock.",
    spec: "Per-Monitor V2 // WH_MOUSE_LL",
  },
  {
    num: "03",
    title: "Honest Activity & Idle Separation",
    description:
      "Tracks transitions between mouse-active and idle periods using a configurable threshold (60s default) while excluding paused, suspended, and locked time without claiming mouse motion equals human productivity.",
    spec: "Configurable 60s Idle Engine",
  },
  {
    num: "04",
    title: "Privacy-First Application Attribution",
    description:
      "Identifies foreground Windows processes via Win32 APIs without capturing window titles, URLs, document names, keystrokes, clipboard text, or screenshots.",
    spec: "Zero Window Titles // Zero Keylogs",
  },
  {
    num: "05",
    title: "Atomic Local SQLite Storage",
    description:
      "Buffers raw movement in RAM and commits aggregated deltas atomically every 10 seconds (or 500 events) into a WAL-mode SQLite database with crash safety, retention pruning, and CSV export.",
    spec: "%LOCALAPPDATA%\\MousePulse",
  },
];

export const ENGINE_SPECS: Array<[string, string]> = [
  ["HOOK API", "WH_MOUSE_LL"],
  ["DPI MODE", "Per-Monitor V2"],
  ["METRIC", "Virtual Pixels"],
  ["IDLE GATE", "60s Default"],
  ["FLUSH RATE", "10s / 500 Evts"],
  ["STORAGE", "SQLite (WAL)"],
  ["PLATFORM", "Windows 10 / 11"],
];

export interface FaqItem {
  question: string;
  answer: string;
}

export const FAQS: FaqItem[] = [
  {
    question: "Does MousePulse record keystrokes, passwords, or screenshots?",
    answer:
      "No. MousePulse never hooks the keyboard, never reads clipboard contents, never takes screenshots, and never captures window titles or browser URLs. Only aggregate pointer distance, click/scroll counts, active/idle durations, and process executable names are persisted.",
  },
  {
    question: "Are raw cursor coordinates stored on disk?",
    answer:
      "No. Individual (x, y) pointer coordinates are processed transiently in memory into Euclidean distance segments and immediately discarded. Only daily, hourly, monitor-geometry, and per-application aggregates are saved to SQLite.",
  },
  {
    question: "Why does Windows SmartScreen warn when opening the installer?",
    answer:
      "MousePulse is an independent release without an enterprise EV code-signing certificate yet, so Windows may show 'Windows protected your PC' on first launch. Click 'More info' and then 'Run anyway' to proceed with the per-user install.",
  },
  {
    question: "Where is my data stored, and how do I remove it?",
    answer:
      "All analytics live locally in %LOCALAPPDATA%\\MousePulse\\mousepulse.db alongside settings.json and rotating logs. You can export everything to CSV or wipe all stored statistics with one click in Settings. Uninstalling removes the app binaries from %LOCALAPPDATA%\\Programs\\MousePulse while preserving your local database unless you choose to delete it.",
  },
];
