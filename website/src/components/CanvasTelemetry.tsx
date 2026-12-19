import { useEffect, useRef } from "react";
import { useReducedMotion } from "framer-motion";

interface TrailSample {
  x: number;
  y: number;
  born: number;
}

interface CanvasTelemetryProps {
  onMetricsChange: (metrics: { x: number; y: number; distancePx: number }) => void;
}

/**
 * Full-viewport ambient cursor trail & hairline coordinate layer.
 * Uses a single lightweight 2D canvas without blocking pointer interaction.
 */
export default function CanvasTelemetry({ onMetricsChange }: CanvasTelemetryProps) {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const reducedMotion = useReducedMotion();

  useEffect(() => {
    const canvas = canvasRef.current;
    if (!canvas) return;
    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    const isCoarsePointer = window.matchMedia("(pointer: coarse)").matches;
    if (isCoarsePointer) return;

    let width = window.innerWidth;
    let height = window.innerHeight;
    const dpr = Math.min(window.devicePixelRatio || 1, 2);

    const resize = () => {
      width = window.innerWidth;
      height = window.innerHeight;
      canvas.width = Math.floor(width * dpr);
      canvas.height = Math.floor(height * dpr);
      canvas.style.width = `${width}px`;
      canvas.style.height = `${height}px`;
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    };
    resize();

    const samples: TrailSample[] = [];
    let lastPos: { x: number; y: number } | null = null;
    let cursorPos: { x: number; y: number } | null = null;
    let totalDistance = 0;
    let rafId = 0;

    const onPointerMove = (e: PointerEvent) => {
      const x = e.clientX;
      const y = e.clientY;
      cursorPos = { x, y };

      if (lastPos) {
        const dx = x - lastPos.x;
        const dy = y - lastPos.y;
        const dist = Math.hypot(dx, dy);
        if (dist >= 2.5) {
          totalDistance += dist;
          lastPos = { x, y };
          if (!reducedMotion) {
            samples.push({ x, y, born: performance.now() });
            if (samples.length > 42) samples.shift();
          }
          onMetricsChange({
            x: Math.round(x),
            y: Math.round(y),
            distancePx: totalDistance,
          });
        }
      } else {
        lastPos = { x, y };
        onMetricsChange({
          x: Math.round(x),
          y: Math.round(y),
          distancePx: totalDistance,
        });
      }
    };

    const onPointerLeave = () => {
      lastPos = null;
      cursorPos = null;
    };

    const render = (now: number) => {
      ctx.clearRect(0, 0, width, height);

      // Fade out older path segments (1.1s lifetime)
      while (samples.length > 0 && now - samples[0].born > 1100) {
        samples.shift();
      }

      if (!reducedMotion && samples.length > 1) {
        for (let i = 1; i < samples.length; i++) {
          const prev = samples[i - 1];
          const curr = samples[i];
          const age = (now - curr.born) / 1100;
          const alpha = Math.max(0, 1 - age) * 0.38;

          ctx.beginPath();
          ctx.moveTo(prev.x, prev.y);
          ctx.lineTo(curr.x, curr.y);
          ctx.strokeStyle = `rgba(185, 85, 56, ${alpha.toFixed(3)})`;
          ctx.lineWidth = 1.15;
          ctx.stroke();
        }
      }

      // Subtle architectural crosshair & moss-olive reticle on pointer
      if (cursorPos) {
        const { x, y } = cursorPos;
        ctx.strokeStyle = "rgba(164, 161, 138, 0.28)";
        ctx.lineWidth = 0.75;

        ctx.beginPath();
        ctx.moveTo(x - 14, y);
        ctx.lineTo(x + 14, y);
        ctx.moveTo(x, y - 14);
        ctx.lineTo(x, y + 14);
        ctx.stroke();
      }

      rafId = window.requestAnimationFrame(render);
    };

    window.addEventListener("resize", resize);
    window.addEventListener("pointermove", onPointerMove, { passive: true });
    document.addEventListener("mouseleave", onPointerLeave);
    rafId = window.requestAnimationFrame(render);

    return () => {
      window.cancelAnimationFrame(rafId);
      window.removeEventListener("resize", resize);
      window.removeEventListener("pointermove", onPointerMove);
      document.removeEventListener("mouseleave", onPointerLeave);
    };
  }, [onMetricsChange, reducedMotion]);

  return <canvas ref={canvasRef} className="ambient-cursor-canvas" aria-hidden="true" />;
}
