import { useEffect, useState } from "react";
import { motion, useMotionValue, useReducedMotion, useSpring } from "framer-motion";

type CursorMode = "default" | "interactive" | "text";

/**
 * Low-latency custom cursor for fine-pointer desktop devices.
 * Core pointer dot tracks 1:1 with zero spring lag; outer reticle springs smoothly
 * and reacts to buttons, links, catalog rows, and text inputs.
 */
export default function CustomCursor() {
  const reducedMotion = useReducedMotion();
  const [enabled, setEnabled] = useState(false);
  const [visible, setVisible] = useState(false);
  const [pressed, setPressed] = useState(false);
  const [mode, setMode] = useState<CursorMode>("default");

  const rawX = useMotionValue(-100);
  const rawY = useMotionValue(-100);
  const ringX = useSpring(rawX, { stiffness: 460, damping: 34, mass: 0.3 });
  const ringY = useSpring(rawY, { stiffness: 460, damping: 34, mass: 0.3 });

  useEffect(() => {
    const finePointer = window.matchMedia("(pointer: fine)").matches;
    if (!finePointer || reducedMotion) {
      setEnabled(false);
      document.body.classList.remove("has-custom-cursor");
      return;
    }

    setEnabled(true);
    document.body.classList.add("has-custom-cursor");

    const detectMode = (target: EventTarget | null): CursorMode => {
      if (!(target instanceof HTMLElement)) return "default";
      if (target.closest("input, textarea, [contenteditable='true']")) {
        return "text";
      }
      if (target.closest("a, button, [role='option'], [role='button'], label")) {
        return "interactive";
      }
      return "default";
    };

    const onMove = (e: PointerEvent) => {
      rawX.set(e.clientX);
      rawY.set(e.clientY);
      setVisible(true);
      setMode(detectMode(e.target));
    };

    const onDown = () => setPressed(true);
    const onUp = () => setPressed(false);
    const onLeave = () => setVisible(false);
    const onEnter = () => setVisible(true);

    window.addEventListener("pointermove", onMove, { passive: true });
    window.addEventListener("pointerdown", onDown);
    window.addEventListener("pointerup", onUp);
    document.addEventListener("mouseleave", onLeave);
    document.addEventListener("mouseenter", onEnter);

    return () => {
      document.body.classList.remove("has-custom-cursor");
      window.removeEventListener("pointermove", onMove);
      window.removeEventListener("pointerdown", onDown);
      window.removeEventListener("pointerup", onUp);
      document.removeEventListener("mouseleave", onLeave);
      document.removeEventListener("mouseenter", onEnter);
    };
  }, [rawX, rawY, reducedMotion]);

  if (!enabled || !visible || mode === "text") {
    return null;
  }

  const isInteractive = mode === "interactive";

  return (
    <div className="custom-cursor-layer" aria-hidden="true">
      {/* Trailing geometric reticle */}
      <motion.div
        className={`cursor-reticle${isInteractive ? " is-interactive" : ""}`}
        style={{ x: ringX, y: ringY }}
        animate={{
          scale: pressed ? 0.82 : isInteractive ? 1.45 : 1,
        }}
        transition={{ duration: 0.14, ease: "easeOut" }}
      />

      {/* Instant 1:1 precision core dot */}
      <motion.div
        className={`cursor-core${isInteractive ? " is-interactive" : ""}`}
        style={{ x: rawX, y: rawY }}
        animate={{
          scale: pressed ? 0.75 : isInteractive ? 0.65 : 1,
        }}
        transition={{ duration: 0.1 }}
      />
    </div>
  );
}
