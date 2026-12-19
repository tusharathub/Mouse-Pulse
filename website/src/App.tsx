import { useRef, useState } from "react";
import {
  AnimatePresence,
  MotionConfig,
  motion,
  useMotionValue,
  useSpring,
} from "framer-motion";
import {
  Activity,
  AppWindow,
  Download,
  Monitor,
  MousePointer2,
  ShieldCheck,
} from "lucide-react";

const REPO_URL = "https://github.com/tusharathub/Mouse-Pulse";
const INSTALLER_URL = `${REPO_URL}/releases/latest/download/MousePulse-Setup-0.1.0.exe`;
const PORTABLE_URL = `${REPO_URL}/releases/latest/download/MousePulse-win64-portable.zip`;

interface ClickRipple {
  id: number;
  x: number;
  y: number;
}

const FEATURES = [
  {
    code: "01 // TRACKING",
    icon: MousePointer2,
    title: "System-Wide Pixel Distance",
    description:
      "Captures cursor movement via Windows low-level hooks and calculates Euclidean pixel distance across browsers, IDEs, design tools, and File Explorer.",
  },
  {
    code: "02 // DISPLAYS",
    icon: Monitor,
    title: "Multi-Monitor & DPI Aware",
    description:
      "Handles virtual desktop coordinates (including negative coordinates), mixed display resolutions, and Per-Monitor V2 DPI scaling cleanly.",
  },
  {
    code: "03 // ANALYTICS",
    icon: Activity,
    title: "Clicks, Scrolls & Idle Engine",
    description:
      "Breaks down left/right/middle clicks, wheel events, hourly charts, daily/weekly/monthly reports, and active vs. idle time.",
  },
  {
    code: "04 // APPS",
    icon: AppWindow,
    title: "Foreground App Usage",
    description:
      "Tracks foreground duration and mouse-active time per application (process & app name only) with CSV export and retention controls.",
  },
];

const PRIVACY_POINTS = [
  <>
    All metrics live locally in <code>%LOCALAPPDATA%\MousePulse\mousepulse.db</code>.
  </>,
  <>
    <strong>Zero keystrokes</strong>, typed text, clipboard contents, or screenshots are ever
    recorded.
  </>,
  <>
    <strong>No document titles or URLs</strong> are collected by default, and raw pointer coordinates
    are not stored.
  </>,
  <>Visible system tray status with instant Pause, Stop, CSV Export, and Clear All Data.</>,
];

function CrosshairDivider() {
  return (
    <div className="divider" aria-hidden="true">
      <motion.span
        initial={{ opacity: 0, rotate: -45 }}
        whileInView={{ opacity: 1, rotate: 0 }}
        viewport={{ once: true, amount: 0.5 }}
        transition={{ duration: 0.35 }}
      >
        +
      </motion.span>
      <motion.div
        className="divider-line"
        initial={{ scaleX: 0 }}
        whileInView={{ scaleX: 1 }}
        viewport={{ once: true, amount: 0.5 }}
        transition={{ duration: 0.55, ease: "easeOut" }}
      />
      <motion.span
        initial={{ opacity: 0, rotate: 45 }}
        whileInView={{ opacity: 1, rotate: 0 }}
        viewport={{ once: true, amount: 0.5 }}
        transition={{ duration: 0.35 }}
      >
        +
      </motion.span>
    </div>
  );
}

function TelemetryPlayground() {
  const cardRef = useRef<HTMLDivElement>(null);
  const lastPos = useRef<{ x: number; y: number } | null>(null);
  const rippleId = useRef(0);

  const [distancePx, setDistancePx] = useState(0);
  const [clicks, setClicks] = useState(0);
  const [events, setEvents] = useState(0);
  const [ripples, setRipples] = useState<ClickRipple[]>([]);

  const pointerX = useMotionValue(180);
  const pointerY = useMotionValue(140);
  const smoothX = useSpring(pointerX, { stiffness: 260, damping: 24 });
  const smoothY = useSpring(pointerY, { stiffness: 260, damping: 24 });

  const handleMouseMove = (e: React.MouseEvent<HTMLDivElement>) => {
    const rect = cardRef.current?.getBoundingClientRect();
    if (!rect) return;
    const x = e.clientX - rect.left;
    const y = e.clientY - rect.top;
    pointerX.set(x);
    pointerY.set(y);

    if (lastPos.current) {
      const dx = x - lastPos.current.x;
      const dy = y - lastPos.current.y;
      const step = Math.hypot(dx, dy);
      if (step > 0.5) {
        setDistancePx((prev) => prev + step);
        setEvents((prev) => prev + 1);
      }
    }
    lastPos.current = { x, y };
  };

  const handleMouseLeave = () => {
    lastPos.current = null;
  };

  const handleClick = (e: React.MouseEvent<HTMLDivElement>) => {
    const rect = cardRef.current?.getBoundingClientRect();
    if (!rect) return;
    const x = e.clientX - rect.left;
    const y = e.clientY - rect.top;
    const id = ++rippleId.current;
    setClicks((prev) => prev + 1);
    setRipples((prev) => [...prev.slice(-4), { id, x, y }]);
    window.setTimeout(() => {
      setRipples((prev) => prev.filter((item) => item.id !== id));
    }, 650);
  };

  return (
    <motion.div
      ref={cardRef}
      className="demo-card"
      onMouseMove={handleMouseMove}
      onMouseLeave={handleMouseLeave}
      onClick={handleClick}
      initial={{ opacity: 0, y: 24 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.55, delay: 0.15 }}
      whileHover={{ borderColor: "#ff4d5a" }}
    >
      <div className="demo-grid-bg" />
      <motion.div className="demo-orb" style={{ left: smoothX, top: smoothY }} />

      <AnimatePresence>
        {ripples.map((r) => (
          <motion.div
            key={r.id}
            className="demo-pulse-ring"
            style={{ left: r.x, top: r.y }}
            initial={{ scale: 0.5, opacity: 0.95 }}
            animate={{ scale: 3.4, opacity: 0 }}
            exit={{ opacity: 0 }}
            transition={{ duration: 0.6, ease: "easeOut" }}
          />
        ))}
      </AnimatePresence>

      <div className="demo-header">
        <span>LIVE TELEMETRY PREVIEW</span>
        <span className="demo-pill">ACTIVE</span>
      </div>

      <div className="demo-hint">Move or click inside this card to test Euclidean tracking</div>

      <div className="demo-stats">
        <div className="demo-stat">
          <div className="demo-stat-label">Distance</div>
          <div className="demo-stat-value accent">{distancePx.toFixed(1)} px</div>
        </div>
        <div className="demo-stat">
          <div className="demo-stat-label">Clicks</div>
          <div className="demo-stat-value">{clicks}</div>
        </div>
        <div className="demo-stat">
          <div className="demo-stat-label">Events</div>
          <div className="demo-stat-value">{events}</div>
        </div>
        <div className="demo-stat">
          <div className="demo-stat-label">Storage</div>
          <div className="demo-stat-value">SQLite</div>
        </div>
      </div>
    </motion.div>
  );
}

export default function App() {
  return (
    <MotionConfig reducedMotion="user">
      <motion.header
        className="site-header"
        initial={{ y: -24, opacity: 0 }}
        animate={{ y: 0, opacity: 1 }}
        transition={{ duration: 0.4 }}
      >
        <div className="container header-inner">
          <a className="brand" href="#">
            <img src={`${import.meta.env.BASE_URL}favicon.svg`} alt="MousePulse icon" />
            <span>MousePulse</span>
            <span className="brand-version">v0.1.0</span>
          </a>
          <nav className="nav-links" aria-label="Primary">
            <a href="#features">Features</a>
            <a href="#privacy">Privacy</a>
            <a href="#download">Download</a>
            <a href={REPO_URL} target="_blank" rel="noopener noreferrer">
              GitHub
            </a>
          </nav>
        </div>
      </motion.header>

      <main className="container">
        <section className="hero">
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.5 }}
          >
            <div className="eyebrow">
              <motion.span
                className="eyebrow-dot"
                animate={{ scale: [1, 1.35, 1], opacity: [0.8, 1, 0.8] }}
                transition={{ duration: 2, repeat: Infinity, ease: "easeInOut" }}
              />
              <span>WINDOWS 10 &amp; 11 • 100% LOCAL SQLITE</span>
            </div>

            <h1>
              Every pixel your cursor travels, <span>measured locally.</span>
            </h1>

            <p className="hero-lead">
              MousePulse runs quietly in your Windows system tray, measuring system-wide cursor
              pixel distance, clicks, scrolls, active vs. idle time, and foreground application
              usage—without browser extensions or cloud telemetry.
            </p>

            <div className="cta-row">
              <motion.a
                className="btn btn-primary"
                href={INSTALLER_URL}
                whileHover={{ y: -2, scale: 1.02 }}
                whileTap={{ scale: 0.98 }}
                transition={{ type: "spring", stiffness: 400, damping: 24 }}
              >
                <Download size={17} />
                <span>Download Installer (.exe)</span>
              </motion.a>

              <motion.a
                className="btn btn-secondary"
                href={PORTABLE_URL}
                whileHover={{ y: -2 }}
                whileTap={{ scale: 0.98 }}
              >
                <span>Portable ZIP (64-bit)</span>
              </motion.a>
            </div>

            <div className="hero-meta">
              Windows 10 / 11 (x64) • No Python required •{" "}
              <a href={`${REPO_URL}/releases`} target="_blank" rel="noopener noreferrer">
                GitHub Releases
              </a>
            </div>
          </motion.div>

          <TelemetryPlayground />
        </section>

        <CrosshairDivider />

        <section id="features">
          <motion.div
            className="section-head"
            initial={{ opacity: 0, y: 16 }}
            whileInView={{ opacity: 1, y: 0 }}
            viewport={{ once: true, amount: 0.4 }}
            transition={{ duration: 0.4 }}
          >
            <p className="section-label">Core Capabilities</p>
            <h2>Built for accuracy across multi-monitor Windows setups</h2>
          </motion.div>

          <div className="grid">
            {FEATURES.map((feature, index) => {
              const Icon = feature.icon;
              return (
                <motion.article
                  key={feature.code}
                  className="card"
                  initial={{ opacity: 0, y: 22 }}
                  whileInView={{ opacity: 1, y: 0 }}
                  viewport={{ once: true, amount: 0.2 }}
                  transition={{ duration: 0.4, delay: index * 0.08 }}
                  whileHover={{ y: -4 }}
                >
                  <div className="card-top">
                    <span>{feature.code}</span>
                    <span>+</span>
                  </div>
                  <div className="card-icon">
                    <Icon size={18} />
                  </div>
                  <h3>{feature.title}</h3>
                  <p>{feature.description}</p>
                </motion.article>
              );
            })}
          </div>
        </section>

        <CrosshairDivider />

        <section id="privacy">
          <motion.div
            className="section-head"
            initial={{ opacity: 0, y: 16 }}
            whileInView={{ opacity: 1, y: 0 }}
            viewport={{ once: true, amount: 0.4 }}
            transition={{ duration: 0.4 }}
          >
            <p className="section-label">Local-First Guarantee</p>
            <h2>Your input activity never leaves your PC</h2>
          </motion.div>

          <motion.div
            className="panel"
            initial={{ opacity: 0, y: 20 }}
            whileInView={{ opacity: 1, y: 0 }}
            viewport={{ once: true, amount: 0.25 }}
            transition={{ duration: 0.45 }}
          >
            <h3>Strict Privacy Design</h3>
            <ul className="privacy-list">
              {PRIVACY_POINTS.map((point, index) => (
                <motion.li
                  key={index}
                  initial={{ opacity: 0, x: -10 }}
                  whileInView={{ opacity: 1, x: 0 }}
                  viewport={{ once: true, amount: 0.4 }}
                  transition={{ duration: 0.3, delay: index * 0.07 }}
                >
                  <ShieldCheck size={17} />
                  <span>{point}</span>
                </motion.li>
              ))}
            </ul>
          </motion.div>
        </section>

        <CrosshairDivider />

        <section id="download">
          <motion.div
            className="section-head"
            initial={{ opacity: 0, y: 16 }}
            whileInView={{ opacity: 1, y: 0 }}
            viewport={{ once: true, amount: 0.4 }}
            transition={{ duration: 0.4 }}
          >
            <p className="section-label">Install</p>
            <h2>Get MousePulse v0.1.0 for Windows</h2>
          </motion.div>

          <motion.div
            className="panel"
            initial={{ opacity: 0, y: 20 }}
            whileInView={{ opacity: 1, y: 0 }}
            viewport={{ once: true, amount: 0.25 }}
            transition={{ duration: 0.45 }}
          >
            <div className="cta-row">
              <motion.a
                className="btn btn-primary"
                href={INSTALLER_URL}
                whileHover={{ y: -2, scale: 1.02 }}
                whileTap={{ scale: 0.98 }}
              >
                <Download size={17} />
                <span>Download MousePulse-Setup-0.1.0.exe</span>
              </motion.a>
              <motion.a
                className="btn btn-secondary"
                href={PORTABLE_URL}
                whileHover={{ y: -2 }}
                whileTap={{ scale: 0.98 }}
              >
                <span>Download Portable ZIP</span>
              </motion.a>
            </div>
            <p style={{ color: "var(--text-secondary)", margin: 0 }}>
              Installs per-user under <code>%LOCALAPPDATA%\Programs\MousePulse</code> without
              requiring administrator privileges.
            </p>
            <div className="smartscreen-note">
              <strong>Windows SmartScreen note:</strong> Because independent releases are not yet
              signed with an enterprise EV code-signing certificate, Windows may show{" "}
              <em>"Windows protected your PC"</em> on first launch. Click <strong>More info</strong>{" "}
              and then <strong>Run anyway</strong> to install.
            </div>
          </motion.div>
        </section>
      </main>

      <footer className="site-footer">
        <div className="container footer-inner">
          <span>MousePulse • Local-first Windows cursor activity tracker</span>
          <span>
            <a href={REPO_URL} target="_blank" rel="noopener noreferrer">
              Source &amp; Releases on GitHub
            </a>
          </span>
        </div>
      </footer>
    </MotionConfig>
  );
}
