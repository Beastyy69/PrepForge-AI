"use client";

import { motion, useReducedMotion } from "motion/react";

// Peeche dheere-dheere chalne wala grid background.
// Grid lines diagonal direction me slowly slide karti hain (1 cell = 48px, 14 second me).
// Kinaron pe fade (mask) taaki content ke peeche saaf aur classic lage.
const CELL = 48;

export function AnimatedBackground({ className = "" }: { className?: string }) {
  const reduce = useReducedMotion();
  return (
    <div
      aria-hidden
      className={`pointer-events-none absolute inset-0 -z-10 overflow-hidden ${className}`}
      style={{
        maskImage: "radial-gradient(ellipse 80% 70% at 50% 40%, black 35%, transparent 80%)",
        WebkitMaskImage: "radial-gradient(ellipse 80% 70% at 50% 40%, black 35%, transparent 80%)",
      }}
    >
      <motion.div
        className="absolute inset-0"
        style={{
          // Grid line ka rang: muted text colour ka 22% - light aur dark dono me subtle par dikhne wala
          backgroundImage:
            "linear-gradient(to right, color-mix(in srgb, var(--muted) 22%, transparent) 1px, transparent 1px), linear-gradient(to bottom, color-mix(in srgb, var(--muted) 22%, transparent) 1px, transparent 1px)",
          backgroundSize: `${CELL}px ${CELL}px`,
        }}
        animate={reduce ? undefined : { backgroundPosition: ["0px 0px", `${CELL}px ${CELL}px`] }}
        transition={{ duration: 14, repeat: Infinity, ease: "linear" }}
      />
    </div>
  );
}
