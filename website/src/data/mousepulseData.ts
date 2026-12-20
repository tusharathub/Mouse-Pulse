export const REPO_URL = "https://github.com/tusharathub/Mouse-Pulse";
export const RELEASES_URL = `${REPO_URL}/releases`;
export const PORTABLE_URL = `${REPO_URL}/releases/latest/download/MousePulse-win64-portable.zip`;
export const PORTFOLIO_URL = "https://newport-gilt.vercel.app/";
export const LINKEDIN_URL = "https://www.linkedin.com/in/tushar-nailwal/";

export interface CatalogViewRow {
  id: string;
  code: string;
  name: string;
  summary: string;
  badge: string;
  screenshot: string;
  alt: string;
}

export const CATALOG_VIEWS: CatalogViewRow[] = [
  {
    id: "dashboard",
    code: "MP-01-DASH",
    name: "Dashboard",
    summary: "Today's pixel distance, clicks, active vs. idle time & top apps",
    badge: "Live View",
    screenshot: "screenshots/dashboard.png",
    alt: "MousePulse Windows Dashboard showing cursor distance, clicks, active mouse time, hourly bar chart, and top apps",
  },
  {
    id: "charts",
    code: "MP-02-CHRT",
    name: "Activity Charts",
    summary: "Hour-by-hour distance, hourly clicks & 7 / 14 / 30 day trends",
    badge: "Hourly",
    screenshot: "screenshots/charts.png",
    alt: "MousePulse Activity Charts view displaying hourly distance, hourly click activity, and daily trend",
  },
  {
    id: "applications",
    code: "MP-03-APPS",
    name: "Applications",
    summary: "Compare open foreground time against active mouse time per app",
    badge: "Per-App",
    screenshot: "screenshots/applications.png",
    alt: "MousePulse Applications view comparing foreground minutes vs mouse-active minutes per Windows app",
  },
  {
    id: "history",
    code: "MP-04-HIST",
    name: "History",
    summary: "Daily, weekly & monthly reports with one-click CSV export",
    badge: "Reports",
    screenshot: "screenshots/history.png",
    alt: "MousePulse History view showing daily report bar chart and archival metrics table",
  },
];

export const PRIVACY_SPECS: Array<[string, string, string]> = [
  ["SPEC-01", "Keystrokes & Passwords", "Never recorded"],
  ["SPEC-02", "Screenshots & Clipboard", "Never captured"],
  ["SPEC-03", "Window Titles & URLs", "Never saved"],
  ["SPEC-04", "Storage Location", "%LOCALAPPDATA%\\MousePulse"],
  ["SPEC-05", "Multi-Monitor & DPI", "Negative coords & mixed scaling"],
];

export const ARCHIVE_SPECS: Array<[string, string]> = [
  ["PLATFORM", "Windows 10 & Windows 11 (64-bit)"],
  ["MONITORS", "Single & multi-monitor setups (mixed DPI)"],
  ["IDLE TIMEOUT", "60 seconds by default (adjustable in Settings)"],
  ["DATA FILE", "%LOCALAPPDATA%\\MousePulse\\mousepulse.db"],
  ["DISTRIBUTION", "Portable ZIP — extract and launch MousePulse.exe"],
  ["WHAT IS SKIPPED", "Keystrokes, screenshots, clipboard & window titles"],
];

export const ARCHIVE_FAQ: Array<{ q: string; a: string }> = [
  {
    q: "Does MousePulse record keystrokes or screenshots?",
    a: "No. It only tracks mouse movement, clicks, scrolls, and which app is in front. Keystrokes, clipboard text, screenshots, and window titles are never recorded.",
  },
  {
    q: "Are my exact cursor positions saved?",
    a: "No. Mouse positions are only used in memory to calculate distance, then discarded. Only summary totals are saved on your PC.",
  },
  {
    q: "Does it work across multiple monitors?",
    a: "Yes. MousePulse handles dual monitors, different screen sizes, and Windows display scaling automatically.",
  },
  {
    q: "Why does Windows show a SmartScreen warning?",
    a: "Because MousePulse is an independent release without a paid code-signing certificate yet. After extracting the ZIP, run MousePulse.exe and click 'More info' then 'Run anyway'.",
  },
  {
    q: "How do I uninstall or delete my data?",
    a: "Because it runs as a portable app, quit MousePulse from the system tray (disable Windows startup in Settings first if enabled) and delete the extracted folder. To erase saved stats too, clear them in Settings or delete %LOCALAPPDATA%\\MousePulse.",
  },
];
