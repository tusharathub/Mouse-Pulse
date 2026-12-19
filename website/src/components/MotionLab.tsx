import { useRef, useState } from "react";
import { AnimatePresence, motion, useMotionValue, useSpring } from "framer-motion";
import { ENGINE_SPECS } from "../data/mousepulseData";

interface TrailPoint {
  x: number;
  y: number;
}

interface ClickPulse {
  id: number;
  x: number;
  y: number;
}

const INITIAL_PATH: TrailPoint[] = [
  { x: 44, y: 210 },
  { x: 86, y: 162 },
  { x: 132, y: 184 },
  { x: 176, y: 118 },
  { x: 220, y: 142 },
  { x: 256, y: 92 },
  { x: 288, y: 116 },
];

export default function MotionLab() {
  const boardRef = useRef<HTMLDivElement>(null);
  const lastPoint = useRef<TrailPoint | null>(null);
  const pulseCounter = useRef(0);

  const [trail, setTrail] = useState<TrailPoint[]>(INITIAL_PATH);
  const [distancePx, setDistancePx] = useState<number>(318.6);
  const [clicks, setClicks] = useState<number>(3);
  const [coords, setCoords] = useState<TrailPoint>({ x: 288, y: 116 });
  const [lastSegment, setLastSegment] = useState<number>(40.0);
  const [pulses, setPulses] = useState<ClickPulse[]>([]);

  const cursorX = useMotionValue(288);
  const cursorY = useMotionValue(116);
  const smoothX = useSpring(cursorX, { stiffness: 280, damping: 26 });
  const smoothY = useSpring(cursorY, { stiffness: 280, damping: 26 });

  const handlePointerMove = (e: React.PointerEvent<HTMLDivElement>) => {
    const rect = boardRef.current?.getBoundingClientRect();
    if (!rect) return;
    const x = Math.round(e.clientX - rect.left);
    const y = Math.round(e.clientY - rect.top);

    cursorX.set(x);
    cursorY.set(y);
    setCoords({ x, y });

    if (lastPoint.current) {
      const dx = x - lastPoint.current.x;
      const dy = y - lastPoint.current.y;
      const seg = Math.hypot(dx, dy);
      if (seg >= 3) {
        setDistancePx((prev) => prev + seg);
        setLastSegment(seg);
        setTrail((prev) => [...prev.slice(-34), { x, y }]);
        lastPoint.current = { x, y };
      }
    } else {
      lastPoint.current = { x, y };
    }
  };

  const handlePointerLeave = () => {
    lastPoint.current = null;
  };

  const handleBoardClick = (e: React.PointerEvent<HTMLDivElement>) => {
    const target = e.target as HTMLElement;
    if (target.closest("button")) return;
    const rect = boardRef.current?.getBoundingClientRect();
    if (!rect) return;
    const x = Math.round(e.clientX - rect.left);
    const y = Math.round(e.clientY - rect.top);
    const id = ++pulseCounter.current;
    setClicks((prev) => prev + 1);
    setPulses((prev) => [...prev.slice(-5), { id, x, y }]);
    window.setTimeout(() => {
      setPulses((prev) => prev.filter((item) => item.id !== id));
    }, 700);
  };

  const handleReset = () => {
    lastPoint.current = null;
    setTrail([]);
    setDistancePx(0);
    setClicks(0);
    setLastSegment(0);
  };

  const polylinePoints = trail.map((pt) => `${pt.x},${pt.y}`).join(" ");

  return (
    <section id="telemetry" className="broadsheet-section">
      <div className="broadsheet-grid">
        {/* Left Charcoal Editorial Ledger Column (RANE inspired) */}
        <aside className="broadsheet-sidebar">
          <div>
            <div className="sidebar-kicker">SECTION 02 // ENGINE ARCHITECTURE</div>
            <h2 className="sidebar-stack">
              PIXEL
              <br />
              MOTION
              <br />
              ENGINE
            </h2>
            <p className="sidebar-lead">
              Every cursor displacement summed across your virtual desktop, then discarded from RAM.
            </p>
          </div>

          <div className="sidebar-ledger">
            {ENGINE_SPECS.map(([label, value]) => (
              <div key={label} className="ledger-row">
                <span>{label}</span>
                <strong>{value}</strong>
              </div>
            ))}
          </div>

          <div className="sidebar-odometer">
            <div className="odometer-label">LIVE SPECIMEN ODOMETER</div>
            <div className="odometer-val">{distancePx.toFixed(1)} PX</div>
            <div className="odometer-coords">
              POS ({coords.x}, {coords.y}) &bull; CLICKS {clicks} &bull; STEP{" "}
              {lastSegment.toFixed(1)}px
            </div>
          </div>
        </aside>

        {/* Right Ivory Drafting Canvas */}
        <div className="broadsheet-canvas-col">
          <div className="folio-rule-strip">
            <span>FIG. A // TRAJECTORY</span>
            <span className="folio-center">
              VIRTUAL DESKTOP EUCLIDEAN PATH &bull; NO COORDINATES STORED
            </span>
            <span>WIN 10 / 11</span>
          </div>

          <div
            ref={boardRef}
            className="motion-lab"
            onPointerMove={handlePointerMove}
            onPointerLeave={handlePointerLeave}
            onPointerDown={handleBoardClick}
            role="region"
            aria-label="Interactive Euclidean cursor path demonstrator"
          >
            <div className="motion-lab-grid" />

            <svg className="motion-lab-svg" aria-hidden="true">
              {trail.length > 1 && (
                <polyline
                  points={polylinePoints}
                  fill="none"
                  stroke="#B95538"
                  strokeWidth="1.75"
                  strokeLinecap="round"
                  strokeLinejoin="round"
                />
              )}
              {trail.map((pt, idx) => (
                <circle
                  key={`${pt.x}-${pt.y}-${idx}`}
                  cx={pt.x}
                  cy={pt.y}
                  r={idx === trail.length - 1 ? 4 : 2.2}
                  fill={idx === trail.length - 1 ? "#25251F" : "#77765D"}
                />
              ))}
            </svg>

            {/* Smooth cursor crosshair follower */}
            <motion.div
              aria-hidden="true"
              style={{
                position: "absolute",
                left: smoothX,
                top: smoothY,
                width: 24,
                height: 24,
                marginLeft: -12,
                marginTop: -12,
                border: "1px solid #25251F",
                borderRadius: "50%",
                pointerEvents: "none",
                zIndex: 2,
              }}
            />

            {/* Click ripples */}
            <AnimatePresence>
              {pulses.map((p) => (
                <motion.span
                  key={p.id}
                  aria-hidden="true"
                  style={{
                    position: "absolute",
                    left: p.x,
                    top: p.y,
                    width: 14,
                    height: 14,
                    marginLeft: -7,
                    marginTop: -7,
                    border: "1.5px solid #B95538",
                    borderRadius: "50%",
                    pointerEvents: "none",
                    zIndex: 2,
                  }}
                  initial={{ scale: 0.6, opacity: 0.95 }}
                  animate={{ scale: 3.6, opacity: 0 }}
                  exit={{ opacity: 0 }}
                  transition={{ duration: 0.65, ease: "easeOut" }}
                />
              ))}
            </AnimatePresence>

            <div className="motion-lab-top">
              <span>DRAFTING FIELD // MOVE OR CLICK TO TRACE PATH</span>
              <button type="button" className="motion-lab-reset" onClick={handleReset}>
                Reset Path
              </button>
            </div>

            <div className="motion-lab-center-ring">
              <div className="motion-lab-formula">
                d = &radic;((x&#x2082; &minus; x&#x2081;)&sup2; + (y&#x2082; &minus; y&#x2081;)&sup2;)
              </div>
              <div className="motion-lab-caption">
                Consecutive deltas accumulate in RAM, flush every 10s
              </div>
            </div>

            <div className="motion-lab-bottom">
              <span>ANCHOR RESET ON: PAUSE / SLEEP / LOCK / DISPLAY CHANGE</span>
              <span>UNITS: PHYSICAL VIRTUAL PIXELS</span>
            </div>
          </div>

          <div className="broadsheet-footnote">
            <h3>Built for Multi-Monitor Accuracy</h3>
            <p>
              MousePulse runs on a dedicated low-level hook thread that immediately forwards every
              event via <code>CallNextHookEx</code>—ensuring zero cursor stutter across browsers,
              IDEs, design tools, and full-screen apps.
            </p>
          </div>
        </div>
      </div>
    </section>
  );
}
