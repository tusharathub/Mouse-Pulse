import { useEffect } from "react";
import { AnimatePresence, motion } from "framer-motion";
import { X } from "lucide-react";
import { ARCHIVE_FAQ, ARCHIVE_SPECS } from "../data/mousepulseData";

const EASE: [number, number, number, number] = [0.16, 1, 0.3, 1];

interface ArchiveDrawerProps {
  open: boolean;
  onClose: () => void;
}

/**
 * Slide-over archival drawer holding technical specs, local data path reference, and Q&A.
 */
export default function ArchiveDrawer({ open, onClose }: ArchiveDrawerProps) {
  useEffect(() => {
    if (!open) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") onClose();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [open, onClose]);

  return (
    <AnimatePresence>
      {open && (
        <>
          <motion.div
            className="drawer-backdrop"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            transition={{ duration: 0.25 }}
            onClick={onClose}
            aria-hidden="true"
          />

          <motion.aside
            className="archive-drawer"
            role="dialog"
            aria-modal="true"
            aria-label="Technical Specifications and Frequently Asked Questions"
            initial={{ x: "100%" }}
            animate={{ x: "0%" }}
            exit={{ x: "100%" }}
            transition={{ duration: 0.38, ease: EASE }}
          >
            <div className="drawer-header">
              <div>
                <div className="drawer-kicker">DETAILS &amp; HELP</div>
                <h2 className="drawer-title">Specs &amp; FAQ</h2>
              </div>
              <button
                type="button"
                className="drawer-close"
                onClick={onClose}
                aria-label="Close specifications drawer"
              >
                <span>CLOSE</span>
                <X size={15} />
              </button>
            </div>

            <div className="drawer-body">
              <div className="drawer-section-label">01 — QUICK SPECS</div>
              <div className="drawer-ledger">
                {ARCHIVE_SPECS.map(([label, value]) => (
                  <div key={label} className="drawer-ledger-row">
                    <span>{label}</span>
                    <strong>{value}</strong>
                  </div>
                ))}
              </div>

              <div className="drawer-section-label" style={{ marginTop: "2.25rem" }}>
                02 — COMMON QUESTIONS
              </div>
              <div className="drawer-faq-list">
                {ARCHIVE_FAQ.map((item, i) => (
                  <article key={item.q} className="drawer-faq-item">
                    <div className="drawer-faq-q">
                      <span>0{i + 1}</span>
                      <h3>{item.q}</h3>
                    </div>
                    <p>{item.a}</p>
                  </article>
                ))}
              </div>
            </div>
          </motion.aside>
        </>
      )}
    </AnimatePresence>
  );
}
