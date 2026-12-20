import { useMemo, useState } from "react";
import { AnimatePresence, motion } from "framer-motion";
import { CATALOG_VIEWS } from "../data/mousepulseData";

const EASE: [number, number, number, number] = [0.16, 1, 0.3, 1];

/**
 * Interactive Rivet-style catalog table with peach (#FFB078) row highlights
 * paired with live MousePulse desktop screenshots.
 */
export default function AppCatalog() {
  const [query, setQuery] = useState("");
  const [activeId, setActiveId] = useState<string>(CATALOG_VIEWS[0].id);

  const filteredRows = useMemo(() => {
    const q = query.trim().toLowerCase();
    if (!q) return CATALOG_VIEWS;
    return CATALOG_VIEWS.filter(
      (row) =>
        row.code.toLowerCase().includes(q) ||
        row.name.toLowerCase().includes(q) ||
        row.summary.toLowerCase().includes(q) ||
        row.badge.toLowerCase().includes(q)
    );
  }, [query]);

  const activeRow =
    CATALOG_VIEWS.find((row) => row.id === activeId) ?? CATALOG_VIEWS[0];

  return (
    <section id="interface" className="catalog-section">
      <div className="wrap">
        <div className="breadcrumb-mono">MOUSEPULSE / APP CATALOG</div>
        <h2 className="rivet-section-title">App catalog</h2>

        <div className="filter-block">
          <label htmlFor="catalog-filter" className="filter-label">
            Filter screens
          </label>
          <input
            id="catalog-filter"
            type="text"
            className="filter-input"
            placeholder="Dashboard, charts, apps or history"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
          />
        </div>

        <div className="catalog-table" role="listbox" aria-label="Application views">
          {filteredRows.length === 0 ? (
            <div className="catalog-empty">No screens match &ldquo;{query}&rdquo;.</div>
          ) : (
            filteredRows.map((row) => {
              const isSelected = row.id === activeRow.id;
              return (
                <motion.button
                  key={row.id}
                  type="button"
                  role="option"
                  aria-selected={isSelected}
                  className={`catalog-row${isSelected ? " is-selected" : ""}`}
                  onMouseEnter={() => setActiveId(row.id)}
                  onFocus={() => setActiveId(row.id)}
                  onClick={() => setActiveId(row.id)}
                  whileTap={{ scale: 0.996 }}
                >
                  <span className="col-code">{row.code}</span>
                  <span className="col-name">{row.name}</span>
                  <span className="col-summary">{row.summary}</span>
                  <span className="col-badge">{row.badge}</span>
                </motion.button>
              );
            })
          )}
        </div>

        <div className="catalog-preview">
          <div className="preview-bar">
            <span>MOUSEPULSE.EXE — {activeRow.name.toUpperCase()}</span>
            <span>{activeRow.code}</span>
          </div>
          <div className="preview-img-wrap">
            <AnimatePresence mode="wait">
              <motion.img
                key={activeRow.id}
                src={`${import.meta.env.BASE_URL}${activeRow.screenshot}`}
                alt={activeRow.alt}
                width={1830}
                height={1170}
                className="preview-img"
                initial={{ opacity: 0, y: 6 }}
                animate={{ opacity: 1, y: 0 }}
                exit={{ opacity: 0 }}
                transition={{ duration: 0.22, ease: EASE }}
              />
            </AnimatePresence>
          </div>
        </div>
      </div>
    </section>
  );
}
