export const REPO_URL = "https://github.com/tusharathub/Mouse-Pulse";
export const RELEASES_URL = `${REPO_URL}/releases`;
export const INSTALLER_URL = `${REPO_URL}/releases/latest/download/MousePulse-Setup-0.1.0.exe`;
export const PORTABLE_URL = `${REPO_URL}/releases/latest/download/MousePulse-win64-portable.zip`;

export interface ShowcaseChapter {
  id: string;
  num: string;
  label: string;
  title: string;
  screenshot: string;
  alt: string;
  thesis: string;
  facts: Array<[string, string]>;
}

export const SHOWCASE_CHAPTERS: ShowcaseChapter[] = [
  {
    id: "dashboard",
    num: "01",
    label: "DASHBOARD",
    title: "Your Day at a Glance",
    screenshot: "screenshots/dashboard.png",
    alt: "MousePulse desktop Dashboard showing cursor distance, clicks, active vs idle time, hourly chart, and top apps",
    thesis:
      "See today's cursor distance, clicks, active time, idle time, and top apps on one calm screen.",
    facts: [
      ["DISTANCE", "Measured in screen pixels"],
      ["ACTIVE TIME", "Pauses when you step away"],
      ["CONTROLS", "Start, Pause, or Stop anytime"],
    ],
  },
  {
    id: "charts",
    num: "02",
    label: "CHARTS",
    title: "Hour-by-Hour Breakdown",
    screenshot: "screenshots/charts.png",
    alt: "MousePulse Activity Charts view displaying hourly distance, clicks, and daily trend",
    thesis:
      "Spot your busiest hours and compare your movement over the last 7, 14, or 30 days.",
    facts: [
      ["HOURLY", "24-hour distance and clicks"],
      ["TRENDS", "7, 14, or 30 day view"],
      ["HISTORY", "Pick any past date"],
    ],
  },
  {
    id: "applications",
    num: "03",
    label: "APPLICATIONS",
    title: "Time by Application",
    screenshot: "screenshots/applications.png",
    alt: "MousePulse Applications view comparing time spent open vs active mouse time per app",
    thesis:
      "Compare how long each app stays open against how much you actively move and click inside it.",
    facts: [
      ["TRACKS", "App name only"],
      ["IGNORES", "Window titles & browser URLs"],
      ["WORKS IN", "Browsers, IDEs, Office & desktop"],
    ],
  },
  {
    id: "history",
    num: "04",
    label: "HISTORY",
    title: "Daily, Weekly & Monthly",
    screenshot: "screenshots/history.png",
    alt: "MousePulse History view showing daily report bar chart and summary table",
    thesis:
      "Look back over months of activity and export your numbers to CSV whenever you need them.",
    facts: [
      ["REPORTS", "Daily, weekly, and monthly"],
      ["EXPORT", "Save to CSV in one click"],
      ["PRIVACY", "Wipe all data anytime"],
    ],
  },
];

export const ARCHIVE_SPECS: Array<[string, string]> = [
  ["PLATFORM", "Windows 10 & Windows 11 (64-bit)"],
  ["MONITORS", "Single & multi-monitor setups (mixed DPI)"],
  ["IDLE TIMEOUT", "60 seconds by default (adjustable in Settings)"],
  ["DATA FILE", "%LOCALAPPDATA%\\MousePulse\\mousepulse.db"],
  ["INSTALL FOLDER", "%LOCALAPPDATA%\\Programs\\MousePulse"],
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
    a: "Because MousePulse is an independent release without a paid code-signing certificate yet. Click 'More info' and 'Run anyway' to install.",
  },
  {
    q: "How do I export or delete my data?",
    a: "Open Settings inside the app to export everything as CSV files or erase all stored data in one click.",
  },
];
