"use client";

import { Braces, Briefcase, Building2, Code2, FileText, GitBranch, MessagesSquare, Mic, Terminal, Timer } from "lucide-react";
import { motion, useMotionValue, useReducedMotion, useSpring, useTransform } from "motion/react";
import { useEffect, useRef } from "react";
import { cn } from "@/lib/utils";

const ICONS = [
  { Icon: Code2, x: "8%", y: "22%", size: 28, delay: 0, dur: 9 },
  { Icon: Briefcase, x: "88%", y: "18%", size: 26, delay: 1.2, dur: 11 },
  { Icon: Terminal, x: "14%", y: "72%", size: 24, delay: 0.6, dur: 10 },
  { Icon: MessagesSquare, x: "80%", y: "68%", size: 30, delay: 2, dur: 12 },
  { Icon: Braces, x: "46%", y: "86%", size: 22, delay: 1.6, dur: 9.5 },
  { Icon: Building2, x: "94%", y: "45%", size: 24, delay: 0.3, dur: 13 },
  { Icon: FileText, x: "4%", y: "48%", size: 22, delay: 2.4, dur: 10.5 },
  { Icon: Mic, x: "64%", y: "12%", size: 22, delay: 0.9, dur: 8.5 },
  { Icon: GitBranch, x: "28%", y: "10%", size: 20, delay: 1.8, dur: 11.5 },
  { Icon: Timer, x: "70%", y: "88%", size: 20, delay: 2.8, dur: 9 },
];

/**
 * Living backdrop for dark hero sections: drifting brand-coloured light, a slowly
 * panning grid, floating study icons and a soft spotlight that follows the pointer.
 * Purely decorative (aria-hidden) and calm when the user prefers reduced motion.
 */
export function AnimatedBackground({ className, icons = true, intensity = 1 }: { className?: string; icons?: boolean; intensity?: number }) {
  const reduce = useReducedMotion();
  const ref = useRef<HTMLDivElement>(null);
  const mx = useMotionValue(0.5);
  const my = useMotionValue(0.3);
  const sx = useSpring(mx, { stiffness: 60, damping: 20 });
  const sy = useSpring(my, { stiffness: 60, damping: 20 });
  const left = useTransform(sx, (v) => `${v * 100}%`);
  const top = useTransform(sy, (v) => `${v * 100}%`);

  useEffect(() => {
    if (reduce) return;
    const el = ref.current?.parentElement;
    if (!el) return;
    const onMove = (e: PointerEvent) => {
      const r = el.getBoundingClientRect();
      mx.set((e.clientX - r.left) / r.width);
      my.set((e.clientY - r.top) / r.height);
    };
    el.addEventListener("pointermove", onMove);
    return () => el.removeEventListener("pointermove", onMove);
  }, [mx, my, reduce]);

  return (
    <div ref={ref} aria-hidden className={cn("pointer-events-none absolute inset-0 -z-10 overflow-hidden", className)}>
      {/* panning grid */}
      <motion.div
        className="bg-grid-dark mask-fade-b absolute -inset-[64px]"
        animate={reduce ? undefined : { x: [0, 32], y: [0, 32] }}
        transition={{ duration: 6, repeat: Infinity, ease: "linear" }}
      />

      {/* drifting colour fields */}
      <motion.div
        className="absolute left-[10%] top-[-20%] h-[520px] w-[620px] rounded-full bg-[#3559f5] blur-[130px]"
        style={{ opacity: 0.32 * intensity }}
        animate={reduce ? undefined : { x: [0, 120, -40, 0], y: [0, 60, 120, 0], scale: [1, 1.15, 0.95, 1] }}
        transition={{ duration: 22, repeat: Infinity, ease: "easeInOut" }}
      />
      <motion.div
        className="absolute right-[-10%] top-[10%] h-[460px] w-[520px] rounded-full bg-[#6f5cf6] blur-[140px]"
        style={{ opacity: 0.22 * intensity }}
        animate={reduce ? undefined : { x: [0, -140, 30, 0], y: [0, 80, -30, 0], scale: [1, 0.9, 1.1, 1] }}
        transition={{ duration: 26, repeat: Infinity, ease: "easeInOut" }}
      />
      <motion.div
        className="absolute bottom-[-25%] left-[35%] h-[380px] w-[480px] rounded-full bg-[#c9f65b] blur-[150px]"
        style={{ opacity: 0.08 * intensity }}
        animate={reduce ? undefined : { x: [0, 90, -90, 0], y: [0, -50, 0, 0] }}
        transition={{ duration: 30, repeat: Infinity, ease: "easeInOut" }}
      />

      {/* pointer spotlight */}
      {!reduce && (
        <motion.div
          className="absolute h-[420px] w-[420px] -translate-x-1/2 -translate-y-1/2 rounded-full bg-[radial-gradient(circle,rgb(142_162_251/0.18),transparent_65%)]"
          style={{ left, top }}
        />
      )}

      {/* floating study icons */}
      {icons &&
        ICONS.map(({ Icon, x, y, size, delay, dur }, i) => (
          <motion.span
            key={i}
            className="absolute hidden text-white/[0.13] sm:block"
            style={{ left: x, top: y }}
            initial={{ opacity: 0, scale: 0.6 }}
            animate={reduce ? { opacity: 1, scale: 1 } : { opacity: 1, scale: 1, y: [0, -18, 0, 12, 0], rotate: [0, 8, -6, 4, 0] }}
            transition={{
              opacity: { duration: 1, delay: 0.4 + i * 0.08 },
              scale: { duration: 1, delay: 0.4 + i * 0.08 },
              y: { duration: dur, delay, repeat: Infinity, ease: "easeInOut" },
              rotate: { duration: dur * 1.3, delay, repeat: Infinity, ease: "easeInOut" },
            }}
          >
            <Icon style={{ width: size, height: size }} strokeWidth={1.5} />
          </motion.span>
        ))}

      {/* rising particles */}
      {!reduce &&
        Array.from({ length: 14 }).map((_, i) => (
          <motion.span
            key={`p${i}`}
            className="absolute bottom-0 h-1 w-1 rounded-full bg-white/40"
            style={{ left: `${(i * 37) % 100}%` }}
            animate={{ y: [0, -520 - (i % 4) * 80], opacity: [0, 0.8, 0] }}
            transition={{ duration: 7 + (i % 5), delay: i * 0.7, repeat: Infinity, ease: "easeOut" }}
          />
        ))}
    </div>
  );
}
