import type { ReactNode } from "react";
import { motion } from "framer-motion";

const EDITORIAL_EASE: [number, number, number, number] = [0.16, 1, 0.3, 1];

const lineVariants = {
  hidden: { y: "108%", opacity: 0 },
  visible: { y: "0%", opacity: 1 },
};

interface MaskLineProps {
  children: ReactNode;
  delay?: number;
  className?: string;
  immediate?: boolean;
}

/**
 * Editorial baseline mask reveal.
 * Triggers animation from the unshifted outer mask so overflow-clipped
 * inner text is never missed by IntersectionObserver.
 */
export function MaskLine({
  children,
  delay = 0,
  className = "",
  immediate = false,
}: MaskLineProps) {
  return (
    <motion.span
      className={`mask-line-outer ${className}`}
      initial="hidden"
      {...(immediate
        ? { animate: "visible" }
        : { whileInView: "visible", viewport: { once: true, amount: 0.08 } })}
    >
      <motion.span
        className="mask-line-inner"
        variants={lineVariants}
        transition={{ duration: 0.72, delay, ease: EDITORIAL_EASE }}
      >
        {children}
      </motion.span>
    </motion.span>
  );
}

interface CurtainRevealProps {
  children: ReactNode;
  delay?: number;
  className?: string;
}

/**
 * Crisp architectural clip-path reveal for frames and figures.
 */
export function CurtainReveal({ children, delay = 0, className = "" }: CurtainRevealProps) {
  return (
    <motion.div
      className={className}
      initial={{ clipPath: "inset(6% 0% 0% 0%)", opacity: 0.01 }}
      whileInView={{ clipPath: "inset(0% 0% 0% 0%)", opacity: 1 }}
      viewport={{ once: true, amount: 0.08 }}
      transition={{ duration: 0.85, delay, ease: EDITORIAL_EASE }}
    >
      {children}
    </motion.div>
  );
}
