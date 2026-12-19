import { useRef, useState } from "react";
import { AnimatePresence, motion, useMotionValueEvent, useScroll } from "framer-motion";
import { SHOWCASE_CHAPTERS } from "../data/mousepulseData";

const EASE: [number, number, number, number] = [0.16, 1, 0.3, 1];

export default function StickyShowcase() {
  const trackRef = useRef<HTMLDivElement>(null);
  const [activeIndex, setActiveIndex] = useState(0);

  const { scrollYProgress } = useScroll({
    target: trackRef,
    offset: ["start start", "end end"],
  });

  useMotionValueEvent(scrollYProgress, "change", (latest) => {
    const idx = Math.min(
      SHOWCASE_CHAPTERS.length - 1,
      Math.max(0, Math.floor(latest * SHOWCASE_CHAPTERS.length))
    );
    setActiveIndex(idx);
  });

  const jumpToChapter = (index: number) => {
    const el = trackRef.current;
    if (!el) return;
    const rect = el.getBoundingClientRect();
    const docTop = window.scrollY + rect.top;
    const scrollable = Math.max(1, el.offsetHeight - window.innerHeight);
    const ratio = (index + 0.12) / SHOWCASE_CHAPTERS.length;
    window.scrollTo({
      top: docTop + scrollable * ratio,
      behavior: "smooth",
    });
  };

  const current = SHOWCASE_CHAPTERS[activeIndex];

  return (
    <section id="interface" aria-label="Windows Desktop Interface Showcase">
      {/* Desktop: Scroll-Pinned 4-Chapter Sequence */}
      <div ref={trackRef} className="showcase-track">
        <div className="showcase-sticky">
          <aside className="showcase-rail">
            <div className="rail-top">
              <div className="rail-eyebrow">INSIDE THE APP</div>
              <div className="rail-counter">
                <AnimatePresence mode="wait">
                  <motion.span
                    key={current.num}
                    initial={{ y: 18, opacity: 0 }}
                    animate={{ y: 0, opacity: 1 }}
                    exit={{ y: -18, opacity: 0 }}
                    transition={{ duration: 0.25, ease: EASE }}
                  >
                    {current.num}
                  </motion.span>
                </AnimatePresence>
                <span className="rail-counter-total">/ 04</span>
              </div>
            </div>

            <div className="rail-chapters" role="tablist" aria-label="Application Views">
              {SHOWCASE_CHAPTERS.map((chap, idx) => {
                const isActive = idx === activeIndex;
                return (
                  <button
                    key={chap.id}
                    type="button"
                    role="tab"
                    aria-selected={isActive}
                    className={`rail-chapter-btn${isActive ? " is-active" : ""}`}
                    onClick={() => jumpToChapter(idx)}
                  >
                    <span className="rail-chapter-num">{chap.num}</span>
                    <span className="rail-chapter-name">{chap.label}</span>
                  </button>
                );
              })}
            </div>

            <AnimatePresence mode="wait">
              <motion.div
                key={current.id}
                className="rail-copy"
                initial={{ opacity: 0, y: 12 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0, y: -8 }}
                transition={{ duration: 0.28, ease: EASE }}
              >
                <h3 className="rail-title">{current.title}</h3>
                <p className="rail-thesis">{current.thesis}</p>
                <div className="rail-facts">
                  {current.facts.map(([k, v]) => (
                    <div key={k} className="rail-fact-row">
                      <span>{k}</span>
                      <strong>{v}</strong>
                    </div>
                  ))}
                </div>
              </motion.div>
            </AnimatePresence>

            <div className="rail-progress-wrap" aria-hidden="true">
              <div className="rail-progress-label">SCROLL TO EXPLORE</div>
              <div className="rail-progress-track">
                <motion.div
                  className="rail-progress-fill"
                  style={{ scaleX: scrollYProgress }}
                />
              </div>
            </div>
          </aside>

          <div className="showcase-canvas">
            <div className="showcase-window">
              <div className="showcase-window-bar">
                <span>MOUSEPULSE — {current.label}</span>
                <span>{current.num} / 04</span>
              </div>
              <div className="showcase-img-wrap">
                <AnimatePresence mode="wait">
                  <motion.img
                    key={current.id}
                    src={`${import.meta.env.BASE_URL}${current.screenshot}`}
                    alt={current.alt}
                    width={1830}
                    height={1170}
                    className="showcase-img"
                    initial={{ opacity: 0, clipPath: "inset(2% 0% 0% 0%)" }}
                    animate={{ opacity: 1, clipPath: "inset(0% 0% 0% 0%)" }}
                    exit={{ opacity: 0 }}
                    transition={{ duration: 0.32, ease: EASE }}
                  />
                </AnimatePresence>
              </div>
            </div>
          </div>
        </div>
      </div>

      {/* Tablet & Mobile: Clean Stacked Editorial Figures */}
      <div className="showcase-mobile wrap">
        <div className="mobile-section-kicker">INSIDE THE APP</div>
        <h2 className="mobile-section-title">FOUR SIMPLE SCREENS</h2>
        <div className="mobile-figures">
          {SHOWCASE_CHAPTERS.map((chap) => (
            <article key={chap.id} className="mobile-figure">
              <div className="mobile-figure-head">
                <span>FIG. {chap.num}</span>
                <span>{chap.label}</span>
              </div>
              <div className="showcase-window">
                <img
                  src={`${import.meta.env.BASE_URL}${chap.screenshot}`}
                  alt={chap.alt}
                  width={1830}
                  height={1170}
                  className="showcase-img"
                  loading="lazy"
                />
              </div>
              <h3 className="mobile-figure-title">{chap.title}</h3>
              <p className="mobile-figure-thesis">{chap.thesis}</p>
            </article>
          ))}
        </div>
      </div>
    </section>
  );
}
