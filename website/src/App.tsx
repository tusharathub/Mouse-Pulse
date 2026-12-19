import { useState } from "react";
import {
  AnimatePresence,
  MotionConfig,
  motion,
  useMotionValue,
  useSpring,
  useTransform,
} from "framer-motion";
import { ArrowDown, ArrowUpRight, Download, Menu, X } from "lucide-react";
import MotionLab from "./components/MotionLab";
import {
  APP_VIEWS,
  CAPABILITIES,
  FAQS,
  INSTALLER_URL,
  PORTABLE_URL,
  RELEASES_URL,
  REPO_URL,
} from "./data/mousepulseData";

const PRIVACY_CLAIMS = [
  "01 // 100% LOCAL SQLITE STORAGE IN %LOCALAPPDATA%\\MOUSEPULSE",
  "02 // ZERO KEYSTROKES, PASSWORDS, OR CLIPBOARD CAPTURE",
  "03 // ZERO SCREENSHOTS, DOCUMENT TITLES, OR URLS LOGGED",
  "04 // VISIBLE TRAY STATUS, PAUSE, STOP & ONE-CLICK WIPE",
];

export default function App() {
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const [activeViewId, setActiveViewId] = useState<string>(APP_VIEWS[0].id);
  const [openFaqIndex, setOpenFaqIndex] = useState<number | null>(0);

  const activeView = APP_VIEWS.find((v) => v.id === activeViewId) ?? APP_VIEWS[0];

  // Subtle pointer parallax on the Hero desktop application stage
  const mouseRatioX = useMotionValue(0);
  const mouseRatioY = useMotionValue(0);
  const smoothRatioX = useSpring(mouseRatioX, { stiffness: 120, damping: 24 });
  const smoothRatioY = useSpring(mouseRatioY, { stiffness: 120, damping: 24 });
  const frameOffsetX = useTransform(smoothRatioX, [-0.5, 0.5], [-10, 10]);
  const frameOffsetY = useTransform(smoothRatioY, [-0.5, 0.5], [-8, 8]);
  const archOffsetX = useTransform(smoothRatioX, [-0.5, 0.5], [14, -14]);
  const archOffsetY = useTransform(smoothRatioY, [-0.5, 0.5], [10, -10]);

  const handleHeroPointerMove = (e: React.PointerEvent<HTMLElement>) => {
    const rect = e.currentTarget.getBoundingClientRect();
    mouseRatioX.set((e.clientX - rect.left) / rect.width - 0.5);
    mouseRatioY.set((e.clientY - rect.top) / rect.height - 0.5);
  };

  const handleHeroPointerLeave = () => {
    mouseRatioX.set(0);
    mouseRatioY.set(0);
  };

  return (
    <MotionConfig reducedMotion="user">
      {/* Sticky Studio Navigation (Contra Bureau inspired) */}
      <header className="studio-nav">
        <div className="wrap nav-bar">
          <a className="nav-brand" href="#top">
            <span className="nav-monogram">MP</span>
            <span className="nav-word">MousePulse</span>
          </a>

          <div className="nav-edition">EDITION 01 // WIN 10 &amp; 11 // V0.1.0</div>

          <nav className="nav-links" aria-label="Primary">
            <a href="#telemetry">Engine</a>
            <a href="#interface">Interface</a>
            <a href="#capabilities">Capabilities</a>
            <a href="#download">Download</a>
          </nav>

          <button
            type="button"
            className="nav-menu-btn"
            aria-expanded={mobileMenuOpen}
            aria-label="Toggle navigation menu"
            onClick={() => setMobileMenuOpen((prev) => !prev)}
          >
            {mobileMenuOpen ? <X size={15} /> : <Menu size={15} />}
          </button>
        </div>

        <AnimatePresence>
          {mobileMenuOpen && (
            <motion.nav
              className="mobile-drawer"
              aria-label="Mobile navigation"
              initial={{ height: 0, opacity: 0 }}
              animate={{ height: "auto", opacity: 1 }}
              exit={{ height: 0, opacity: 0 }}
              transition={{ duration: 0.22 }}
            >
              <a href="#telemetry" onClick={() => setMobileMenuOpen(false)}>
                01 // Engine Lab
              </a>
              <a href="#interface" onClick={() => setMobileMenuOpen(false)}>
                02 // Desktop Interface
              </a>
              <a href="#capabilities" onClick={() => setMobileMenuOpen(false)}>
                03 // Capabilities &amp; Privacy
              </a>
              <a href="#download" onClick={() => setMobileMenuOpen(false)}>
                04 // Download for Windows
              </a>
            </motion.nav>
          )}
        </AnimatePresence>
      </header>

      <main id="top">
        {/* SECTION 1 — EDITORIAL HERO + REAL WINDOWS APP MOCKUP */}
        <section
          className="hero-section"
          onPointerMove={handleHeroPointerMove}
          onPointerLeave={handleHeroPointerLeave}
        >
          <div className="wrap">
            <motion.div
              className="masthead-wrap"
              initial={{ opacity: 0, y: 24 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ duration: 0.55, ease: [0.22, 1, 0.36, 1] }}
            >
              <h1 className="masthead-title">MOUSEPULSE</h1>
              <span className="masthead-vertical">Utility v0.1.0</span>
            </motion.div>

            <div className="hero-grid">
              <motion.div
                initial={{ opacity: 0, y: 22 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.55, delay: 0.1 }}
              >
                <p className="hero-editorial-copy">
                  A local-first Windows desktop utility measuring <u>pixel distance</u>,{" "}
                  <u>click cadence</u>, and <u>app focus</u> across every screen.
                </p>

                <p className="hero-subcopy">
                  Runs quietly in your system tray without browser extensions, keylogging,
                  screenshots, or cloud telemetry. Every coordinate stays in your RAM and flushes
                  as clean SQLite statistics.
                </p>

                <div className="hero-actions">
                  <motion.a
                    href={INSTALLER_URL}
                    className="btn-outline-pill"
                    whileHover={{ scale: 1.02 }}
                    whileTap={{ scale: 0.98 }}
                  >
                    <Download size={15} />
                    <span>Download for Windows</span>
                  </motion.a>
                  <a href={PORTABLE_URL} className="btn-text-link">
                    Portable ZIP (x64)
                  </a>
                </div>

                <div className="hero-specs-strip">
                  <div>
                    PLATFORM
                    <strong>Windows 10 / 11 (64-bit)</strong>
                  </div>
                  <div>
                    DATABASE
                    <strong>Local SQLite (WAL)</strong>
                  </div>
                </div>
              </motion.div>

              {/* Art-directed layered product window + architectural wireframe */}
              <motion.div
                className="hero-stage"
                initial={{ opacity: 0, y: 28 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ duration: 0.65, delay: 0.18, ease: [0.22, 1, 0.36, 1] }}
              >
                <motion.div
                  className="hero-arch-backdrop"
                  style={{ x: archOffsetX, y: archOffsetY }}
                  aria-hidden="true"
                >
                  {/* Poster 1 inspired geometric wireframe */}
                  <svg viewBox="0 0 200 200" className="hero-wireframe-svg">
                    <ellipse
                      cx="100"
                      cy="100"
                      rx="76"
                      ry="32"
                      fill="none"
                      stroke="#A4A18A"
                      strokeWidth="0.9"
                    />
                    <ellipse
                      cx="100"
                      cy="100"
                      rx="76"
                      ry="54"
                      transform="rotate(24 100 100)"
                      fill="none"
                      stroke="#77765D"
                      strokeWidth="0.9"
                    />
                    <ellipse
                      cx="100"
                      cy="100"
                      rx="76"
                      ry="44"
                      transform="rotate(-32 100 100)"
                      fill="none"
                      stroke="#B66B4D"
                      strokeWidth="1.05"
                    />
                    <circle
                      cx="100"
                      cy="100"
                      r="76"
                      fill="none"
                      stroke="#E9E4D8"
                      strokeOpacity="0.35"
                      strokeWidth="0.8"
                    />
                  </svg>
                </motion.div>

                <motion.div
                  className="hero-window-mockup"
                  style={{ x: frameOffsetX, y: frameOffsetY }}
                >
                  <div className="window-chrome">
                    <div className="window-dots" aria-hidden="true">
                      <span />
                      <span />
                      <span />
                    </div>
                    <span>MousePulse v0.1.0 — Dashboard</span>
                    <span>PER-MONITOR V2</span>
                  </div>
                  <img
                    src={`${import.meta.env.BASE_URL}screenshots/dashboard.png`}
                    alt="Actual MousePulse desktop dashboard showing daily pixel distance, click totals, active mouse time, hourly bar chart, and top Windows apps"
                    className="window-img"
                    width={1830}
                    height={1170}
                  />
                </motion.div>

                <div className="hero-floating-tag">
                  <strong>ACTUAL DESKTOP CAPTURE</strong>
                  <span>Captured from PySide6 / PyQtGraph build</span>
                </div>
              </motion.div>
            </div>

            <div className="hero-footer-bar">
              <div>STORAGE: %LOCALAPPDATA%\MousePulse</div>
              <a href="#telemetry" className="explore-cue" aria-label="Scroll to interactive engine">
                <ArrowDown size={16} />
                <span>Explore</span>
              </a>
              <div className="hero-footer-right">ZERO KEYLOGS // ZERO CLOUD UPLOADS</div>
            </div>
          </div>
        </section>

        {/* SECTION 2 — BROADSHEET SPLIT & INTERACTIVE MOTION LAB */}
        <MotionLab />

        {/* SECTION 3 — ACTUAL WINDOWS APPLICATION SHOWCASE */}
        <section id="interface" className="showcase-section">
          <div className="wrap">
            <div className="section-header-row">
              <div>
                <div className="section-index">SECTION 03 // PRODUCT SHOWCASE</div>
                <h2 className="section-display-title">THE WINDOWS INTERFACE</h2>
              </div>

              <div className="view-tabs" role="tablist" aria-label="Application screens">
                {APP_VIEWS.map((view) => {
                  const isActive = view.id === activeView.id;
                  return (
                    <button
                      key={view.id}
                      type="button"
                      role="tab"
                      aria-selected={isActive}
                      className={`view-tab-btn${isActive ? " active" : ""}`}
                      onClick={() => setActiveViewId(view.id)}
                    >
                      {view.tabLabel}
                    </button>
                  );
                })}
              </div>
            </div>

            <div className="showcase-stage">
              <div className="showcase-frame">
                <div className="window-chrome">
                  <div className="window-dots" aria-hidden="true">
                    <span />
                    <span />
                    <span />
                  </div>
                  <span>MousePulse v0.1.0 — {activeView.title}</span>
                  <span>{activeView.index}</span>
                </div>

                <AnimatePresence mode="wait">
                  <motion.img
                    key={activeView.id}
                    src={`${import.meta.env.BASE_URL}${activeView.screenshot}`}
                    alt={activeView.alt}
                    className="window-img"
                    width={1830}
                    height={1170}
                    initial={{ opacity: 0, y: 8 }}
                    animate={{ opacity: 1, y: 0 }}
                    exit={{ opacity: 0, y: -6 }}
                    transition={{ duration: 0.24, ease: "easeOut" }}
                  />
                </AnimatePresence>
              </div>

              <AnimatePresence mode="wait">
                <motion.aside
                  key={activeView.id}
                  className="showcase-caption-col"
                  initial={{ opacity: 0, y: 12 }}
                  animate={{ opacity: 1, y: 0 }}
                  exit={{ opacity: 0, y: -8 }}
                  transition={{ duration: 0.24 }}
                >
                  <div className="showcase-view-num">{activeView.index}</div>
                  <h3 className="showcase-view-title">{activeView.title}</h3>
                  <p className="showcase-view-desc">{activeView.description}</p>
                  <ul className="showcase-bullets">
                    {activeView.details.map((item) => (
                      <li key={item}>{item}</li>
                    ))}
                  </ul>
                </motion.aside>
              </AnimatePresence>
            </div>
          </div>
        </section>

        {/* SECTION 4 — CAPABILITIES & PRIVACY LEDGER */}
        <section id="capabilities" className="ledger-section">
          <div className="wrap">
            <div className="section-index">SECTION 04 // ENGINEERING &amp; PRIVACY</div>
            <h2 className="section-display-title">DESIGNED FOR SYSTEM-WIDE PRECISION</h2>

            <div className="ledger-table">
              {CAPABILITIES.map((cap, idx) => (
                <motion.article
                  key={cap.num}
                  className="capability-row"
                  initial={{ opacity: 0, y: 14 }}
                  whileInView={{ opacity: 1, y: 0 }}
                  viewport={{ once: true, amount: 0.2 }}
                  transition={{ duration: 0.35, delay: idx * 0.05 }}
                >
                  <div className="cap-num">{cap.num} //</div>
                  <h3 className="cap-title">{cap.title}</h3>
                  <p className="cap-desc">{cap.description}</p>
                  <div className="cap-spec">{cap.spec}</div>
                </motion.article>
              ))}
            </div>

            <motion.div
              className="privacy-banner"
              initial={{ opacity: 0, y: 18 }}
              whileInView={{ opacity: 1, y: 0 }}
              viewport={{ once: true, amount: 0.25 }}
              transition={{ duration: 0.45 }}
            >
              <h3>
                LOCAL BY
                <br />
                <span>ARCHITECTURE.</span>
              </h3>
              <div className="privacy-pills">
                {PRIVACY_CLAIMS.map((claim) => (
                  <div key={claim}>{claim}</div>
                ))}
              </div>
            </motion.div>
          </div>
        </section>

        {/* SECTION 5 — DOWNLOAD & ACCORDION FAQ */}
        <section id="download" className="download-section">
          <div className="wrap download-grid">
            <div>
              <div className="section-index">SECTION 05 // DISTRIBUTION</div>
              <h2 className="download-title">
                GET MOUSEPULSE
                <br />
                <span>FOR WINDOWS.</span>
              </h2>
              <p className="download-note">
                Install per-user under <code>%LOCALAPPDATA%\Programs\MousePulse</code> with no
                administrator UAC prompt, or run the portable 64-bit archive directly.
              </p>

              <div className="hero-actions">
                <a href={INSTALLER_URL} className="btn-solid-brutal">
                  <Download size={15} />
                  <span>MousePulse-Setup-0.1.0.exe</span>
                </a>
                <a href={PORTABLE_URL} className="btn-outline-pill">
                  <span>Portable ZIP</span>
                  <ArrowUpRight size={14} />
                </a>
              </div>

              <a
                href={RELEASES_URL}
                target="_blank"
                rel="noopener noreferrer"
                className="btn-text-link"
              >
                View all releases &amp; checksums on GitHub
              </a>

              <div className="smartscreen-editorial">
                <strong>Windows SmartScreen note:</strong> Because independent builds are not yet
                signed with an enterprise EV code-signing certificate, Windows may display{" "}
                <em>&ldquo;Windows protected your PC&rdquo;</em> on first run. Choose{" "}
                <strong>More info</strong> &rarr; <strong>Run anyway</strong>.
              </div>
            </div>

            <div>
              <div className="faq-header">FREQUENTLY ASKED QUESTIONS</div>
              {FAQS.map((item, idx) => {
                const isOpen = openFaqIndex === idx;
                return (
                  <div key={item.question} className="faq-item">
                    <button
                      type="button"
                      className="faq-trigger"
                      aria-expanded={isOpen}
                      onClick={() => setOpenFaqIndex(isOpen ? null : idx)}
                    >
                      <span>{item.question}</span>
                      <span className="faq-plus">{isOpen ? "−" : "+"}</span>
                    </button>
                    <AnimatePresence initial={false}>
                      {isOpen && (
                        <motion.div
                          className="faq-answer"
                          initial={{ height: 0, opacity: 0 }}
                          animate={{ height: "auto", opacity: 1 }}
                          exit={{ height: 0, opacity: 0 }}
                          transition={{ duration: 0.24, ease: "easeOut" }}
                        >
                          <p>{item.answer}</p>
                        </motion.div>
                      )}
                    </AnimatePresence>
                  </div>
                );
              })}
            </div>
          </div>
        </section>
      </main>

      <footer className="colophon-footer">
        <div className="wrap colophon-grid">
          <span>MOUSEPULSE V0.1.0 &bull; LOCAL-FIRST WINDOWS CURSOR TRACKER</span>
          <div className="colophon-links">
            <a href={REPO_URL} target="_blank" rel="noopener noreferrer">
              GitHub Repository
            </a>
            <a href={RELEASES_URL} target="_blank" rel="noopener noreferrer">
              Releases
            </a>
            <a href="#top">Back to Top &uarr;</a>
          </div>
        </div>
      </footer>
    </MotionConfig>
  );
}
