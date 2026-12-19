import { useCallback, useRef, useState } from "react";
import {
  AnimatePresence,
  MotionConfig,
  motion,
  useScroll,
  useTransform,
} from "framer-motion";
import { ArrowDown, ArrowUpRight, Menu, X } from "lucide-react";
import ArchiveDrawer from "./components/ArchiveDrawer";
import CanvasTelemetry from "./components/CanvasTelemetry";
import { CurtainReveal, MaskLine } from "./components/Reveal";
import StickyShowcase from "./components/StickyShowcase";
import {
  INSTALLER_URL,
  PORTABLE_URL,
  RELEASES_URL,
  REPO_URL,
} from "./data/mousepulseData";

const EASE: [number, number, number, number] = [0.16, 1, 0.3, 1];

export default function App() {
  const [drawerOpen, setDrawerOpen] = useState(false);
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [cursorMetrics, setCursorMetrics] = useState({ x: 0, y: 0, distancePx: 0 });

  const unveilRef = useRef<HTMLDivElement>(null);
  const { scrollYProgress: unveilProgress } = useScroll({
    target: unveilRef,
    offset: ["start end", "center center"],
  });
  const unveilScale = useTransform(unveilProgress, [0, 1], [1.05, 1]);
  const unveilY = useTransform(unveilProgress, [0, 1], [48, 0]);
  const archY = useTransform(unveilProgress, [0, 1], [-24, 18]);

  const handleMetricsChange = useCallback(
    (next: { x: number; y: number; distancePx: number }) => {
      setCursorMetrics(next);
    },
    []
  );

  return (
    <MotionConfig reducedMotion="user">
      <CanvasTelemetry onMetricsChange={handleMetricsChange} />
      <ArchiveDrawer open={drawerOpen} onClose={() => setDrawerOpen(false)} />

      {/* Minimal Top Studio Bar */}
      <header className="studio-header">
        <div className="wrap header-grid">
          <a href="#top" className="brand-mark">
            <span className="brand-circle">MP</span>
            <span className="brand-name">MOUSEPULSE</span>
          </a>

          <div className="live-readout" aria-live="off">
            <span>X {String(cursorMetrics.x).padStart(4, "0")}</span>
            <span>Y {String(cursorMetrics.y).padStart(4, "0")}</span>
            <span className="readout-accent">
              {cursorMetrics.distancePx.toFixed(0)} PX
            </span>
          </div>

          <nav className="header-nav" aria-label="Primary">
            <a href="#interface">App</a>
            <a href="#manifesto">Privacy</a>
            <a href="#download">Download</a>
            <button
              type="button"
              className="header-index-btn"
              onClick={() => setDrawerOpen(true)}
            >
              FAQ
            </button>
          </nav>

          <button
            type="button"
            className="header-mobile-btn"
            aria-expanded={mobileMenuOpen}
            aria-label="Toggle navigation"
            onClick={() => setMobileMenuOpen((prev) => !prev)}
          >
            {mobileMenuOpen ? <X size={16} /> : <Menu size={16} />}
          </button>
        </div>

        <AnimatePresence>
          {mobileMenuOpen && (
            <motion.nav
              className="mobile-menu"
              aria-label="Mobile navigation"
              initial={{ height: 0, opacity: 0 }}
              animate={{ height: "auto", opacity: 1 }}
              exit={{ height: 0, opacity: 0 }}
              transition={{ duration: 0.25, ease: EASE }}
            >
              <a href="#interface" onClick={() => setMobileMenuOpen(false)}>
                The App
              </a>
              <a href="#manifesto" onClick={() => setMobileMenuOpen(false)}>
                Privacy
              </a>
              <a href="#download" onClick={() => setMobileMenuOpen(false)}>
                Download
              </a>
              <button
                type="button"
                onClick={() => {
                  setMobileMenuOpen(false);
                  setDrawerOpen(true);
                }}
              >
                Specs &amp; FAQ
              </button>
            </motion.nav>
          )}
        </AnimatePresence>
      </header>

      <main id="top">
        {/* CHAPTER I — CONTRA BUREAU FULL-VIEWPORT HERO */}
        <section className="hero-chapter">
          <div className="wrap hero-inner">
            <div className="hero-top-stamp">
              <span>WINDOWS 10 &amp; 11</span>
              <span>100% OFFLINE</span>
            </div>

            <div className="hero-masthead-row">
              <h1 className="hero-masthead">
                <MaskLine immediate delay={0.04}>
                  MOUSEPULSE
                </MaskLine>
              </h1>
              <motion.span
                className="hero-vertical-tag"
                initial={{ opacity: 0, y: 12 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.6, delay: 0.25, ease: EASE }}
              >
                v0.1.0
              </motion.span>
            </div>

            <div className="hero-lower-grid">
              <motion.div
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.7, delay: 0.22, ease: EASE }}
              >
                <p className="hero-serif-lead">
                  See how far your <u>mouse travels</u>, how much you <u>click</u>, and which{" "}
                  <u>apps you use</u> — stored only on your PC.
                </p>

                <div className="hero-cta-cluster">
                  <a href={INSTALLER_URL} className="cta-hairline">
                    <span>Download for Windows</span>
                    <ArrowUpRight size={15} />
                  </a>
                  <a href={PORTABLE_URL} className="cta-underline">
                    Portable ZIP
                  </a>
                </div>
              </motion.div>

              <motion.div
                className="hero-space-accent"
                initial={{ opacity: 0, scale: 0.96 }}
                animate={{ opacity: 1, scale: 1 }}
                transition={{ duration: 0.8, delay: 0.3, ease: EASE }}
                aria-hidden="true"
              >
                <div className="hero-instrument">
                  <svg viewBox="0 0 360 250" className="hero-instrument-svg">
                    {/* Calibration crosshairs */}
                    <line x1="24" y1="125" x2="336" y2="125" stroke="#A4A18A" strokeWidth="0.75" strokeDasharray="3 4" />
                    <line x1="180" y1="18" x2="180" y2="232" stroke="#A4A18A" strokeWidth="0.75" strokeDasharray="3 4" />

                    {/* Elliptical studio wireframes */}
                    <circle cx="180" cy="125" r="88" fill="none" stroke="#25251F" strokeOpacity="0.22" strokeWidth="0.9" />
                    <ellipse cx="180" cy="125" rx="134" ry="44" transform="rotate(-18 180 125)" fill="none" stroke="#77765D" strokeOpacity="0.55" strokeWidth="0.9" />
                    <ellipse cx="180" cy="125" rx="112" ry="68" transform="rotate(24 180 125)" fill="none" stroke="#A4A18A" strokeWidth="0.85" />

                    {/* Euclidean movement vector path */}
                    <polyline
                      points="72,174 134,132 180,125 248,82 292,108"
                      fill="none"
                      stroke="#B95538"
                      strokeWidth="1.5"
                    />
                    <circle cx="72" cy="174" r="3" fill="#25251F" />
                    <circle cx="134" cy="132" r="2.5" fill="#B95538" />
                    <circle cx="180" cy="125" r="3.5" fill="#25251F" />
                    <circle cx="292" cy="108" r="3" fill="#B95538" />

                    {/* Moss focal dot + cursor mark */}
                    <circle cx="248" cy="82" r="11" fill="#77765D" />
                    <polygon
                      points="180,125 180,145 186,140 190,148 194,146 190,138 197,137"
                      fill="#25251F"
                    />
                  </svg>

                  <div className="hero-instrument-caption">
                    <span>LIVE CURSOR PATH</span>
                    <span>
                      ({String(cursorMetrics.x).padStart(4, "0")},{" "}
                      {String(cursorMetrics.y).padStart(4, "0")}) &bull;{" "}
                      {cursorMetrics.distancePx.toFixed(0)} PX
                    </span>
                  </div>
                </div>
              </motion.div>
            </div>

            <div className="hero-bottom-meta">
              <span>STAYS ON YOUR PC</span>
              <a href="#unveil" className="hero-explore-anchor" aria-label="Explore MousePulse">
                <svg viewBox="0 0 88 46" className="explore-arc" aria-hidden="true">
                  <path
                    d="M 4 44 A 40 40 0 0 1 84 44"
                    fill="none"
                    stroke="currentColor"
                    strokeWidth="1.25"
                  />
                </svg>
                <ArrowDown size={16} className="explore-arrow" />
                <span>EXPLORE</span>
              </a>
              <span className="hero-bottom-right">NO KEYLOGGING &bull; NO UPLOADS</span>
            </div>
          </div>
        </section>

        {/* CHAPTER II — SCROLL-UNVEILED DESKTOP PRODUCT + WIREFRAME ARCH */}
        <section id="unveil" ref={unveilRef} className="unveil-chapter">
          <div className="wrap">
            <div className="unveil-header">
              <div className="chapter-kicker">THE DESKTOP APP</div>
              <h2 className="unveil-statement">
                <MaskLine>EVERY PIXEL COUNTED.</MaskLine>
                <br />
                <MaskLine delay={0.1}>
                  <span className="text-terracotta">NOTHING UPLOADED.</span>
                </MaskLine>
              </h2>
            </div>

            <div className="unveil-composition">
              {/* Architectural Charcoal Arch & Wireframe Backdrop (Poster 1 inspired) */}
              <motion.div
                className="unveil-arch"
                style={{ y: archY }}
                aria-hidden="true"
              >
                <svg viewBox="0 0 220 220" className="arch-wireframe">
                  <ellipse cx="110" cy="110" rx="84" ry="32" fill="none" stroke="#A4A18A" strokeWidth="0.9" />
                  <ellipse cx="110" cy="110" rx="84" ry="60" transform="rotate(26 110 110)" fill="none" stroke="#77765D" strokeWidth="0.9" />
                  <ellipse cx="110" cy="110" rx="84" ry="48" transform="rotate(-30 110 110)" fill="none" stroke="#B95538" strokeWidth="1.1" />
                  <circle cx="110" cy="110" r="84" fill="none" stroke="#E9E4D8" strokeOpacity="0.28" strokeWidth="0.8" />
                </svg>
              </motion.div>

              {/* Real Application Capture Unveiled via Scroll */}
              <motion.div
                className="unveil-frame"
                style={{ scale: unveilScale, y: unveilY }}
              >
                <CurtainReveal>
                  <div className="unveil-window-bar">
                    <span>MOUSEPULSE FOR WINDOWS</span>
                    <span>DASHBOARD</span>
                  </div>
                  <img
                    src={`${import.meta.env.BASE_URL}screenshots/dashboard.png`}
                    alt="MousePulse native Windows desktop dashboard showing Warm Ivory and Charcoal editorial interface"
                    width={1830}
                    height={1170}
                    className="unveil-img"
                  />
                </CurtainReveal>
              </motion.div>
            </div>
          </div>
        </section>

        {/* CHAPTER III — SCROLL-PINNED 4-SCREEN PRODUCT SHOWCASE */}
        <StickyShowcase />

        {/* CHAPTER IV — RANE BROADSHEET SPLIT MANIFESTO */}
        <section id="manifesto" className="manifesto-chapter">
          <div className="manifesto-grid">
            <div className="manifesto-dark-col">
              <div className="manifesto-kicker">PRIVACY FIRST</div>
              <h2 className="manifesto-stack">
                <MaskLine>BUILT</MaskLine>
                <MaskLine delay={0.06}>WITHOUT</MaskLine>
                <MaskLine delay={0.12}>CLOUD</MaskLine>
                <MaskLine delay={0.18}>
                  <span className="text-terracotta">TRACKING.</span>
                </MaskLine>
              </h2>

              <div className="manifesto-ledger">
                <div>
                  <span>KEYSTROKES</span>
                  <strong>Never recorded</strong>
                </div>
                <div>
                  <span>SCREENSHOTS</span>
                  <strong>Never taken</strong>
                </div>
                <div>
                  <span>WINDOW TITLES</span>
                  <strong>Never saved</strong>
                </div>
                <div>
                  <span>YOUR DATA</span>
                  <strong>Stays on your PC</strong>
                </div>
              </div>
            </div>

            <div className="manifesto-light-col">
              <div className="broadsheet-masthead-bar">
                <span>MOUSEPULSE</span>
                <span>SIMPLE BY DESIGN</span>
                <span>V0.1.0</span>
              </div>

              <div className="orbital-figure">
                <motion.svg
                  viewBox="0 0 320 320"
                  className="orbital-ring-svg"
                  animate={{ rotate: 360 }}
                  transition={{ duration: 48, repeat: Infinity, ease: "linear" }}
                  aria-hidden="true"
                >
                  <defs>
                    <path
                      id="editorialOrbitPath"
                      d="M 160, 160 m -122, 0 a 122,122 0 1,1 244,0 a 122,122 0 1,1 -244,0"
                    />
                  </defs>
                  <text className="orbital-text">
                    <textPath href="#editorialOrbitPath" startOffset="0%">
                      PRIVATE BY DEFAULT &bull; NO ACCOUNTS &bull; NO CLOUD SYNC &bull; NO KEYLOGGING &bull;
                    </textPath>
                  </text>
                </motion.svg>

                <div className="orbital-center-formula">
                  <span>Works everywhere</span>
                  <small>Browsers, IDEs, Office, design tools, and desktop — no extensions needed</small>
                </div>
              </div>

              <div className="manifesto-prose">
                <p>
                  MousePulse runs quietly in your Windows tray. As you move across apps and multiple
                  monitors, it counts pixel distance, clicks, scrolls, and active time.
                </p>
                <p>
                  Nothing ever leaves your computer. There are no accounts or uploads—you can pause,
                  export to CSV, or delete everything in one click.
                </p>
              </div>
            </div>
          </div>
        </section>

        {/* CHAPTER V — CLOSING DOWNLOAD & ARCHIVE INDEX */}
        <section id="download" className="closing-chapter">
          <div className="wrap closing-grid">
            <div>
              <div className="chapter-kicker">DOWNLOAD</div>
              <h2 className="closing-title">
                <MaskLine>GET</MaskLine>
                <br />
                <MaskLine delay={0.08}>
                  <span className="text-terracotta">MOUSEPULSE.</span>
                </MaskLine>
              </h2>
            </div>

            <div className="closing-right">
              <p className="closing-serif">
                Free for Windows 10 &amp; 11 (64-bit). Installs in seconds with no extra setup.
              </p>

              <div className="closing-actions">
                <a href={INSTALLER_URL} className="cta-brutal-dark">
                  <span>Download Installer (.exe)</span>
                  <ArrowUpRight size={16} />
                </a>
                <a href={PORTABLE_URL} className="cta-underline">
                  Portable ZIP
                </a>
                <a
                  href={RELEASES_URL}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="cta-underline"
                >
                  GitHub Releases
                </a>
              </div>

              <div className="closing-notes">
                <p>
                  <strong>SmartScreen note:</strong> Because this is an independent app, Windows may
                  show a warning on first run. Click <em>More info &rarr; Run anyway</em>.
                </p>
                <button
                  type="button"
                  className="dossier-trigger"
                  onClick={() => setDrawerOpen(true)}
                >
                  <span>Read Specs &amp; FAQ</span>
                  <ArrowUpRight size={15} />
                </button>
              </div>
            </div>
          </div>
        </section>
      </main>

      <footer className="studio-colophon">
        <div className="wrap colophon-row">
          <span>MOUSEPULSE &bull; EDITION 01 / V0.1.0 &bull; WINDOWS 10 &amp; 11</span>
          <div className="colophon-links">
            <a href={REPO_URL} target="_blank" rel="noopener noreferrer">
              GitHub
            </a>
            <button type="button" onClick={() => setDrawerOpen(true)}>
              Specs &amp; FAQ
            </button>
            <a href="#top">Top &uarr;</a>
          </div>
        </div>
      </footer>
    </MotionConfig>
  );
}
