import { useCallback, useEffect, useRef, useState } from "react";
import { AnimatePresence, MotionConfig, motion } from "framer-motion";
import { ArrowUpRight, Menu, X } from "lucide-react";
import AppCatalog from "./components/AppCatalog";
import ArchiveDrawer from "./components/ArchiveDrawer";
import CanvasTelemetry from "./components/CanvasTelemetry";
import CustomCursor from "./components/CustomCursor";
import { CurtainReveal, MaskLine } from "./components/Reveal";
import {
  LINKEDIN_URL,
  PORTABLE_URL,
  PORTFOLIO_URL,
  PRIVACY_SPECS,
  RELEASES_URL,
  REPO_URL,
} from "./data/mousepulseData";

const EASE: [number, number, number, number] = [0.16, 1, 0.3, 1];

export default function App() {
  const [drawerOpen, setDrawerOpen] = useState(false);
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [highlightConnect, setHighlightConnect] = useState(false);
  const [cursorMetrics, setCursorMetrics] = useState({ x: 0, y: 0, distancePx: 0 });
  const highlightTimerRef = useRef<number | null>(null);

  useEffect(() => {
    return () => {
      if (highlightTimerRef.current !== null) {
        window.clearTimeout(highlightTimerRef.current);
      }
    };
  }, []);

  const handleConnectClick = () => {
    setMobileMenuOpen(false);
    window.scrollTo({
      top: document.documentElement.scrollHeight,
      behavior: "smooth",
    });
    if (highlightTimerRef.current !== null) {
      window.clearTimeout(highlightTimerRef.current);
    }
    setHighlightConnect(true);
    highlightTimerRef.current = window.setTimeout(() => {
      setHighlightConnect(false);
      highlightTimerRef.current = null;
    }, 1500);
  };

  const handleMetricsChange = useCallback(
    (next: { x: number; y: number; distancePx: number }) => {
      setCursorMetrics(next);
    },
    []
  );

  return (
    <MotionConfig reducedMotion="user">
      <CanvasTelemetry onMetricsChange={handleMetricsChange} />
      <CustomCursor />
      <ArchiveDrawer open={drawerOpen} onClose={() => setDrawerOpen(false)} />

      {/* Solid Matte-Black Rivet Header Bar */}
      <header className="rivet-header">
        <div className="wrap header-inner">
          <a href="#top" className="rivet-brand">
            <span className="rivet-parallelogram" aria-hidden="true" />
            <span className="rivet-wordmark">MOUSEPULSE.</span>
          </a>

          <div className="header-telemetry" aria-live="off">
            <span>X {String(cursorMetrics.x).padStart(4, "0")}</span>
            <span>Y {String(cursorMetrics.y).padStart(4, "0")}</span>
            <span className="telemetry-orange">{cursorMetrics.distancePx.toFixed(0)} PX</span>
          </div>

          <nav className="header-nav" aria-label="Primary">
            <a href="#interface">App</a>
            <a href="#privacy">Privacy</a>
            <a href="#download">Download</a>
            <button
              type="button"
              className="header-connect-btn"
              onClick={handleConnectClick}
            >
              Connect
            </button>
            <button
              type="button"
              className="header-faq-btn"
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
              transition={{ duration: 0.22, ease: EASE }}
            >
              <a href="#interface" onClick={() => setMobileMenuOpen(false)}>
                App Catalog
              </a>
              <a href="#privacy" onClick={() => setMobileMenuOpen(false)}>
                Privacy &amp; Specs
              </a>
              <a href="#download" onClick={() => setMobileMenuOpen(false)}>
                Download
              </a>
              <button type="button" onClick={handleConnectClick}>
                Connect
              </button>
              <button
                type="button"
                onClick={() => {
                  setMobileMenuOpen(false);
                  setDrawerOpen(true);
                }}
              >
                FAQ
              </button>
            </motion.nav>
          )}
        </AnimatePresence>
      </header>

      <main id="top">
        {/* Hero */}
        <section className="hero-section">
          <div className="wrap">
            <div className="breadcrumb-mono">MOUSEPULSE / WINDOWS 10 &amp; 11</div>

            <div className="hero-split">
              <div>
                <h1 className="hero-headline">
                  <MaskLine immediate delay={0.04}>
                    Track every pixel
                  </MaskLine>
                  <br />
                  <MaskLine immediate delay={0.1}>
                    your cursor travels.
                  </MaskLine>
                </h1>

                <motion.p
                  className="hero-copy"
                  initial={{ opacity: 0, y: 12 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ duration: 0.55, delay: 0.16, ease: EASE }}
                >
                  See daily cursor distance, clicks, active time, and app usage across Windows —
                  saved locally in SQLite with zero keylogging or cloud uploads.
                </motion.p>

                <motion.div
                  className="hero-actions"
                  initial={{ opacity: 0, y: 12 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ duration: 0.55, delay: 0.22, ease: EASE }}
                >
                  <a href={PORTABLE_URL} className="btn-orange">
                    <span>Download for Windows (.zip)</span>
                    <ArrowUpRight size={15} />
                  </a>
                  <a
                    href={RELEASES_URL}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="btn-outline"
                  >
                    Release v0.1.0
                  </a>
                </motion.div>

                <div className="hero-meta-line">
                  <span>V0.1.0</span>
                  <span>64-BIT WINDOWS</span>
                  <span>NO PYTHON NEEDED</span>
                </div>
              </div>

              <CurtainReveal delay={0.15} className="hero-shot-wrap">
                <div className="preview-bar">
                  <span>MOUSEPULSE.EXE — DASHBOARD</span>
                  <span>LOCAL SQLITE</span>
                </div>
                <img
                  src={`${import.meta.env.BASE_URL}screenshots/dashboard.png`}
                  alt="MousePulse desktop application dashboard in Stone Ivory, Matte Black, and Signal Orange"
                  width={1830}
                  height={1170}
                  className="preview-img"
                />
              </CurtainReveal>
            </div>
          </div>
        </section>

        {/* Interactive Rivet App Catalog */}
        <AppCatalog />

        {/* Privacy & Technical Spec Sheet */}
        <section id="privacy" className="privacy-section">
          <div className="wrap">
            <div className="breadcrumb-mono">MOUSEPULSE / PRIVACY</div>
            <div className="privacy-head">
              <h2 className="rivet-section-title">Private by default</h2>
              <p className="privacy-lead">
                Nothing ever leaves your PC. MousePulse stores summary counts locally so you can
                pause, export to CSV, or wipe everything anytime.
              </p>
            </div>

            <div className="spec-table">
              {PRIVACY_SPECS.map(([code, label, value]) => (
                <div key={code} className="spec-row">
                  <span className="col-code">{code}</span>
                  <span className="col-name">{label}</span>
                  <span className="col-val">{value}</span>
                </div>
              ))}
            </div>
          </div>
        </section>

        {/* Download Section */}
        <section id="download" className="download-section">
          <div className="wrap download-grid">
            <div>
              <div className="breadcrumb-mono">MOUSEPULSE / RELEASE V0.1.0</div>
              <h2 className="rivet-section-title">Get MousePulse</h2>
              <p className="privacy-lead">
                Extract the portable ZIP anywhere and run <code>MousePulse.exe</code> — no
                installer or administrator rights required.
              </p>
            </div>

            <div className="download-box">
              <div className="hero-actions">
                <a href={PORTABLE_URL} className="btn-orange">
                  <span>Download Portable ZIP (v0.1.0)</span>
                  <ArrowUpRight size={15} />
                </a>
                <a
                  href={RELEASES_URL}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="btn-link"
                >
                  GitHub Releases
                </a>
              </div>
              <p className="smartscreen-line">
                <strong>First launch:</strong> Extract all files first, then run{" "}
                <code>MousePulse.exe</code>. If SmartScreen warns, click{" "}
                <em>More info &rarr; Run anyway</em>. To remove later, quit from tray and delete the
                folder.
              </p>
              <button
                type="button"
                className="faq-link-btn"
                onClick={() => setDrawerOpen(true)}
              >
                <span>Open Specs &amp; FAQ</span>
                <ArrowUpRight size={14} />
              </button>
            </div>
          </div>
        </section>
      </main>

      <footer className="rivet-footer">
        <div className="wrap footer-row">
          <div className="footer-brand">
            <span className="rivet-parallelogram" aria-hidden="true" />
            <span>MOUSEPULSE. V0.1.0</span>
          </div>
          <div className="footer-links">
            <a href={REPO_URL} target="_blank" rel="noopener noreferrer">
              GitHub
            </a>
            <a
              href={PORTFOLIO_URL}
              target="_blank"
              rel="noopener noreferrer"
              className={highlightConnect ? "is-highlighted" : undefined}
            >
              Portfolio
            </a>
            <a
              href={LINKEDIN_URL}
              target="_blank"
              rel="noopener noreferrer"
              className={highlightConnect ? "is-highlighted" : undefined}
            >
              LinkedIn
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
