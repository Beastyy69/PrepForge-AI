"use client";

import { BarChart3, Braces, Briefcase, Building2, Code2, FileText, MessagesSquare, Timer } from "lucide-react";
import { AnimatePresence, motion, useReducedMotion } from "motion/react";
import { useEffect, useState } from "react";

export const PRELOADER_KEY = "pf-preloaded";

const ORBIT = [Code2, Briefcase, MessagesSquare, Timer, Braces, Building2, FileText, BarChart3];
const MIN_MS = 1700;

/**
 * Brand intro shown once per browser session: the PrepForge mark at the centre with
 * study icons orbiting it, and a progress line. An inline head script hides it
 * instantly on later page loads in the same session (see theme-script.ts).
 */
export function Preloader() {
  const reduce = useReducedMotion();
  const [visible, setVisible] = useState(true);

  useEffect(() => {
    if (sessionStorage.getItem(PRELOADER_KEY)) {
      // eslint-disable-next-line react-hooks/set-state-in-effect -- already shown this session
      setVisible(false);
      return;
    }
    document.documentElement.style.overflow = "hidden";
    const start = performance.now();
    let timer: ReturnType<typeof setTimeout>;
    const finish = () => {
      timer = setTimeout(() => {
        sessionStorage.setItem(PRELOADER_KEY, "1");
        setVisible(false);
        document.documentElement.style.overflow = "";
      }, Math.max(0, (reduce ? 400 : MIN_MS) - (performance.now() - start)));
    };
    if (document.readyState === "complete") finish();
    else window.addEventListener("load", finish, { once: true });
    return () => {
      clearTimeout(timer);
      window.removeEventListener("load", finish);
      document.documentElement.style.overflow = "";
    };
  }, [reduce]);

  return (
    <AnimatePresence>
      {visible && (
        <motion.div
          id="pf-preloader"
          role="status"
          aria-label="Loading PrepForge AI"
          className="fixed inset-0 z-[100] grid place-items-center overflow-hidden bg-[#0a0b10]"
          exit={{ opacity: 0, transition: { duration: 0.6, ease: [0.22, 1, 0.36, 1] } }}
        >
          <motion.div
            className="absolute h-[520px] w-[520px] rounded-full bg-[#3559f5]/25 blur-[120px]"
            animate={{ scale: [0.9, 1.1, 0.9] }}
            transition={{ duration: 3, repeat: Infinity, ease: "easeInOut" }}
          />

          <motion.div className="relative flex flex-col items-center" exit={{ scale: 1.15, opacity: 0, transition: { duration: 0.5 } }}>
            <div className="relative grid h-56 w-56 place-items-center">
              {/* orbit rings */}
              <div className="absolute inset-0 rounded-full border border-white/[0.06]" />
              <div className="absolute inset-8 rounded-full border border-dashed border-white/[0.08]" />

              {/* orbiting icons */}
              <motion.div className="absolute inset-0" animate={reduce ? undefined : { rotate: 360 }} transition={{ duration: 8, repeat: Infinity, ease: "linear" }}>
                {ORBIT.map((Icon, i) => {
                  const angle = (i / ORBIT.length) * Math.PI * 2;
                  return (
                    <motion.span
                      key={i}
                      className="absolute grid h-9 w-9 -translate-x-1/2 -translate-y-1/2 place-items-center rounded-xl border border-white/10 bg-white/[0.04] text-white/70"
                      style={{ left: `${50 + Math.cos(angle) * 50}%`, top: `${50 + Math.sin(angle) * 50}%` }}
                      initial={{ opacity: 0, scale: 0 }}
                      animate={{ opacity: 1, scale: 1, rotate: reduce ? 0 : -360 }}
                      transition={{
                        opacity: { delay: 0.1 + i * 0.07, duration: 0.4 },
                        scale: { delay: 0.1 + i * 0.07, type: "spring", stiffness: 260, damping: 18 },
                        rotate: { duration: 8, repeat: Infinity, ease: "linear" },
                      }}
                    >
                      <Icon className={i % 3 === 0 ? "h-4 w-4 text-[#c9f65b]" : "h-4 w-4"} strokeWidth={1.75} />
                    </motion.span>
                  );
                })}
              </motion.div>

              {/* centre mark */}
              <motion.div
                className="relative grid h-20 w-20 place-items-center rounded-3xl bg-[#3559f5] shadow-[0_0_60px_rgb(53_89_245/0.6)]"
                initial={{ scale: 0.4, opacity: 0, rotate: -20 }}
                animate={{ scale: [0.4, 1.08, 1], opacity: 1, rotate: 0 }}
                transition={{ duration: 0.8, ease: [0.22, 1, 0.36, 1] }}
              >
                <motion.span
                  className="absolute inset-0 rounded-3xl border-2 border-[#3559f5]"
                  animate={reduce ? undefined : { scale: [1, 1.6], opacity: [0.7, 0] }}
                  transition={{ duration: 1.6, repeat: Infinity, ease: "easeOut" }}
                />
                {/* eslint-disable-next-line @next/next/no-img-element -- brand artwork */}
                <img src="/brand/mark-white.png" alt="" className="h-9 w-auto" />
              </motion.div>
            </div>

            <motion.div className="mt-10 flex flex-col items-center" initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.35, duration: 0.6 }}>
              {/* eslint-disable-next-line @next/next/no-img-element -- brand artwork */}
              <img src="/brand/logo-white.png" alt="PrepForge AI" className="h-7 w-auto" />
              <div className="mt-6 h-[3px] w-48 overflow-hidden rounded-full bg-white/10">
                <motion.div
                  className="h-full rounded-full bg-gradient-to-r from-[#3559f5] via-[#8ea2fb] to-[#c9f65b]"
                  initial={{ width: "0%" }}
                  animate={{ width: "100%" }}
                  transition={{ duration: (reduce ? 400 : MIN_MS) / 1000, ease: [0.65, 0, 0.35, 1] }}
                />
              </div>
              <p className="mt-3 text-[11px] uppercase tracking-[0.25em] text-white/40">Preparing your interview kit</p>
            </motion.div>
          </motion.div>
        </motion.div>
      )}
    </AnimatePresence>
  );
}
