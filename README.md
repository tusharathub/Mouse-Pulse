<div align="center">

<br />

# ▰ MOUSEPULSE.

### *Every pixel your cursor travels, quietly remembered on your own PC.*

A calm, offline Windows app that measures how far your mouse moves, how often you click, and which apps keep your attention — without ever watching what you type or see.

[**Visit Website**](https://tusharathub.github.io/Mouse-Pulse/) &nbsp;&bull;&nbsp; [**Download for Windows (.zip)**](https://github.com/tusharathub/Mouse-Pulse/releases/latest/download/MousePulse-win64-portable.zip) &nbsp;&bull;&nbsp; [**Releases**](https://github.com/tusharathub/Mouse-Pulse/releases)

<br />

<img src="website/public/screenshots/dashboard.png" alt="MousePulse Windows Dashboard" width="880" />

</div>

---

## Why It Exists

Every day, your hand crosses miles of pixels across browsers, editors, documents, and design tools. **MousePulse** turns that invisible motion into a quiet daily journal — sitting softly in your Windows system tray and summarizing your day in plain numbers.

No accounts. No cloud sync. No subscription. Everything lives in one small file on your own computer.

---

## What It Notices — *and What It Ignores*

| What MousePulse Measures | What It Never Touches |
| :--- | :--- |
| **Screen Distance** — how many pixels your pointer travels each day | **No Keystrokes** — never records a single letter or password |
| **Clicks & Scrolls** — left, right, middle clicks, and wheel turns | **No Screenshots** — never captures your screen |
| **Active vs. Quiet Time** — knows when you step away or lock Windows | **No Window Titles or URLs** — only knows the app name, never what is open inside it |
| **App Focus** — compares time an app is open vs. active mouse time | **No Uploads** — nothing leaves your computer, ever |

---

## Inside the App

<table>
  <tr>
    <td width="50%">
      <img src="website/public/screenshots/charts.png" alt="Activity Charts" />
      <br />
      <strong>Activity Charts</strong> — See your busiest hours and follow your movement across 7, 14, or 30 days.
    </td>
    <td width="50%">
      <img src="website/public/screenshots/applications.png" alt="Applications Breakdown" />
      <br />
      <strong>Applications</strong> — Compare how long an app stays open against how much you actively move inside it.
    </td>
  </tr>
  <tr>
    <td width="50%">
      <img src="website/public/screenshots/history.png" alt="History Reports" />
      <br />
      <strong>History</strong> — Look back over days, weeks, or months, and save everything as spreadsheets anytime.
    </td>
    <td width="50%">
      <br />
      <strong>Built for Every Screen</strong><br /><br />
      Works across laptops, external monitors, mixed screen sizes, web browsers, VS Code, Office, Photoshop, and File Explorer — with zero browser extensions.
      <br /><br />
      Pause tracking, resume, export to CSV, or wipe your history in one click from Settings or the system tray.
    </td>
  </tr>
</table>

---

## Getting Started on Windows

MousePulse runs on **Windows 10 & Windows 11 (64-bit)** without any extra setup:

1. Download **`MousePulse-win64-portable.zip`** from the [latest release](https://github.com/tusharathub/Mouse-Pulse/releases/latest/download/MousePulse-win64-portable.zip).
2. Right-click the ZIP file and choose **Extract All…** into any folder.
3. Open the folder and double-click **`MousePulse.exe`**.

> **First-time Windows note:** Because this is an independent release without a paid signing certificate yet, Windows may show *"Windows protected your PC"* the first time you open it. Click **More info → Run anyway**.

**To remove MousePulse later:** Quit it from the system tray and delete the folder you extracted. Your saved numbers live under `%LOCALAPPDATA%\MousePulse` if you ever want to back them up or remove them too.

---

<details>
<summary><strong>For Developers — Running from Source</strong></summary>

<br />

**Desktop App (Python + PySide6):**
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
pip install -e .
python -m mousepulse
```

Optional launch flags: `--minimized` (start in tray), `--no-autostart`, `--data-dir <path>`, `--debug`.

**Run Tests & Build Portable Bundle:**
```powershell
.\.venv\Scripts\python.exe -m pytest -v
powershell -ExecutionPolicy Bypass -File scripts\build.ps1
```

**Website (`website/`):**
```powershell
cd website
npm install
npm run dev
```

</details>

<br />

<div align="center">
<sub><strong>MOUSEPULSE.</strong> &nbsp;&bull;&nbsp; Made for Windows &nbsp;&bull;&nbsp; 100% Local-First &nbsp;&bull;&nbsp; <a href="https://newport-gilt.vercel.app/">Portfolio</a> &nbsp;&bull;&nbsp; <a href="https://www.linkedin.com/in/tushar-nailwal/">LinkedIn</a></sub>
</div>
