"use client";

// AI Guide player: right side wala "video jaisa" animated guide.
// GIF ki jagah Motion se bana hai - crisp dikhta hai, halka hai, aur pause ho sakta hai.
// 4 scenes loop me chalte hain: timed test -> AI interview -> focus check -> analytics.

import { BarChart3, Bot, Check, Eye, Pause, Play, Timer } from "lucide-react";
import { AnimatePresence, motion, useReducedMotion } from "motion/react";
import { useEffect, useState } from "react";
import { cn } from "@/lib/utils";

const SCENE_MS = 5000;

const SCENES = [
  { key: "test", title: "Timed assessments", caption: "Server-timed tests with sections, negative marking and instant explanations." },
  { key: "interview", title: "AI mock interview", caption: "One question at a time, smart follow-ups and rubric-based practice feedback." },
  { key: "focus", title: "Focus check", caption: "Optional on-device camera reminders to keep you interview-ready." },
  { key: "analytics", title: "Progress analytics", caption: "See weak topics and track improvement over time." },
] as const;

export function AIGuide({ className = "" }: { className?: string }) {
  const reduce = useReducedMotion();
  const [index, setIndex] = useState(0);
  const [paused, setPaused] = useState(false);
  const [hovered, setHovered] = useState(false);
  const playing = !paused && !hovered && !reduce;

  // Har SCENE_MS ke baad agla scene (pause/hover pe ruk jaata hai)
  useEffect(() => {
    if (!playing) return;
    const t = setTimeout(() => setIndex((i) => (i + 1) % SCENES.length), SCENE_MS);
    return () => clearTimeout(t);
  }, [index, playing]);

  const scene = SCENES[index];

  return (
    <div
      className={cn("relative w-full max-w-md", className)}
      onMouseEnter={() => setHovered(true)}
      onMouseLeave={() => setHovered(false)}
      onFocus={() => setHovered(true)}
      onBlur={() => setHovered(false)}
    >
      <motion.div
        initial={{ opacity: 0, y: 24, scale: 0.97 }}
        animate={{ opacity: 1, y: 0, scale: 1 }}
        transition={{ duration: 0.6, ease: [0.22, 1, 0.36, 1], delay: 0.2 }}
        className="overflow-hidden rounded-2xl border border-border bg-surface shadow-xl"
        role="region"
        aria-roledescription="carousel"
        aria-label="PrepForge AI guided tour"
      >
        {/* Video player jaisa top bar */}
        <div className="flex items-center gap-2 border-b border-border px-4 py-2.5">
          <span className="flex gap-1.5" aria-hidden>
            <span className="h-2.5 w-2.5 rounded-full bg-border" />
            <span className="h-2.5 w-2.5 rounded-full bg-border" />
            <span className="h-2.5 w-2.5 rounded-full bg-border" />
          </span>
          <span className="ml-2 flex items-center gap-1.5 text-xs font-medium text-muted">
            <Bot className="h-3.5 w-3.5 text-primary" aria-hidden /> PrepForge AI · Guide
          </span>
          <button
            type="button"
            onClick={() => setPaused((p) => !p)}
            className="ml-auto flex h-7 w-7 items-center justify-center rounded-full text-muted hover:bg-surface-muted hover:text-foreground"
            aria-label={paused ? "Play guide" : "Pause guide"}
          >
            {paused ? <Play className="h-3.5 w-3.5" /> : <Pause className="h-3.5 w-3.5" />}
          </button>
        </div>

        {/* Scene area */}
        <div className="relative h-72 px-5 py-5" aria-live="polite">
          <AnimatePresence mode="wait">
            <motion.div
              key={scene.key}
              initial={{ opacity: 0, x: 24 }}
              animate={{ opacity: 1, x: 0 }}
              exit={{ opacity: 0, x: -24 }}
              transition={{ duration: 0.35, ease: "easeOut" }}
              className="h-full"
            >
              {scene.key === "test" && <TestScene />}
              {scene.key === "interview" && <InterviewScene />}
              {scene.key === "focus" && <FocusScene />}
              {scene.key === "analytics" && <AnalyticsScene />}
            </motion.div>
          </AnimatePresence>
        </div>

        {/* Caption + story-style progress bars */}
        <div className="border-t border-border px-5 py-4">
          <p className="text-sm font-semibold">{scene.title}</p>
          <p className="mt-0.5 min-h-10 text-xs text-muted">{scene.caption}</p>
          <div className="mt-3 flex gap-1.5">
            {SCENES.map((s, i) => (
              <button
                key={s.key}
                type="button"
                onClick={() => setIndex(i)}
                aria-label={`Show: ${s.title}`}
                aria-current={i === index ? "step" : undefined}
                className="h-1.5 flex-1 overflow-hidden rounded-full bg-surface-muted"
              >
                <motion.span
                  key={`${i}-${index}-${playing}`}
                  className="block h-full rounded-full bg-primary"
                  initial={{ width: i < index ? "100%" : "0%" }}
                  animate={{ width: i < index ? "100%" : i === index ? (playing ? "100%" : "35%") : "0%" }}
                  transition={i === index && playing ? { duration: SCENE_MS / 1000, ease: "linear" } : { duration: 0.2 }}
                />
              </button>
            ))}
          </div>
        </div>
      </motion.div>
    </div>
  );
}

// ---------- Scenes ----------

const fadeUp = (delay: number) => ({
  initial: { opacity: 0, y: 10 },
  animate: { opacity: 1, y: 0 },
  transition: { duration: 0.4, delay },
});

function TestScene() {
  const [seconds, setSeconds] = useState(420);
  const [picked, setPicked] = useState(false);
  useEffect(() => {
    const t = setInterval(() => setSeconds((s) => Math.max(0, s - 1)), 1000);
    const p = setTimeout(() => setPicked(true), 1600);
    return () => {
      clearInterval(t);
      clearTimeout(p);
    };
  }, []);
  const mm = String(Math.floor(seconds / 60)).padStart(2, "0");
  const ss = String(seconds % 60).padStart(2, "0");
  const options = ["18", "24", "30", "32"];
  return (
    <div className="flex h-full flex-col">
      <motion.div {...fadeUp(0)} className="flex items-center justify-between text-xs">
        <span className="rounded-full bg-primary-soft px-2 py-0.5 font-medium text-primary">Quantitative · Q1 of 5</span>
        <span className="flex items-center gap-1 font-mono tabular-nums text-muted">
          <Timer className="h-3.5 w-3.5" aria-hidden /> {mm}:{ss}
        </span>
      </motion.div>
      <motion.p {...fadeUp(0.1)} className="mt-3 text-sm font-medium">
        Ages of A and B are in the ratio 3:5 and their sum is 48. What is B&apos;s age?
      </motion.p>
      <div className="mt-3 grid grid-cols-2 gap-2">
        {options.map((o, i) => {
          const isPick = picked && o === "30";
          return (
            <motion.div
              key={o}
              {...fadeUp(0.2 + i * 0.08)}
              className={cn(
                "flex items-center justify-between rounded-lg border px-3 py-2 text-sm transition-colors duration-300",
                isPick ? "border-success bg-success-soft" : "border-border",
              )}
            >
              {o}
              {isPick && (
                <motion.span initial={{ scale: 0 }} animate={{ scale: 1 }} transition={{ type: "spring", stiffness: 400, damping: 15 }}>
                  <Check className="h-4 w-4 text-success" aria-hidden />
                </motion.span>
              )}
            </motion.div>
          );
        })}
      </div>
      <div className="mt-auto">
        <div className="mb-1 flex justify-between text-[11px] text-muted">
          <span>Section progress</span>
          <span>{picked ? "1" : "0"}/5</span>
        </div>
        <div className="h-1.5 overflow-hidden rounded-full bg-surface-muted">
          <motion.div className="h-full rounded-full bg-primary" initial={{ width: "0%" }} animate={{ width: picked ? "20%" : "4%" }} transition={{ duration: 0.6 }} />
        </div>
      </div>
    </div>
  );
}

function InterviewScene() {
  const question = "Explain the difference between a process and a thread.";
  const words = question.split(" ");
  return (
    <div className="flex h-full flex-col gap-3">
      <div className="flex items-start gap-3">
        <div className="relative flex h-10 w-10 shrink-0 items-center justify-center">
          {/* Bolte hue AI ke around pulse rings */}
          {[0, 1].map((r) => (
            <motion.span
              key={r}
              aria-hidden
              className="absolute inset-0 rounded-full bg-primary/30"
              animate={{ scale: [1, 1.7], opacity: [0.5, 0] }}
              transition={{ duration: 1.8, repeat: Infinity, delay: r * 0.9, ease: "easeOut" }}
            />
          ))}
          <span className="relative flex h-10 w-10 items-center justify-center rounded-full bg-primary text-primary-foreground">
            <Bot className="h-5 w-5" aria-hidden />
          </span>
        </div>
        <p className="rounded-2xl rounded-tl-sm bg-surface-muted px-3 py-2 text-sm">
          {words.map((w, i) => (
            <motion.span key={i} initial={{ opacity: 0 }} animate={{ opacity: 1 }} transition={{ delay: 0.15 + i * 0.07 }}>
              {w}{" "}
            </motion.span>
          ))}
        </p>
      </div>
      <motion.p
        initial={{ opacity: 0, y: 10 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ delay: 1.4, duration: 0.4 }}
        className="ml-auto max-w-[85%] rounded-2xl rounded-tr-sm bg-primary-soft px-3 py-2 text-sm"
      >
        A process has its own memory; threads share their process&apos;s memory, for example...
      </motion.p>
      <motion.div
        initial={{ opacity: 0, scale: 0.95 }}
        animate={{ opacity: 1, scale: 1 }}
        transition={{ delay: 2.4, duration: 0.4 }}
        className="mt-auto rounded-xl border border-border p-3"
      >
        <div className="flex items-center justify-between text-xs">
          <span className="font-medium">Practice feedback</span>
          <span className="text-base font-semibold text-success">3.8 / 5</span>
        </div>
        <div className="mt-2 grid grid-cols-3 gap-1.5 text-[11px]">
          {[["Relevance", 4], ["Depth", 3], ["Examples", 4]].map(([k, v], i) => (
            <div key={k} className="rounded-md bg-surface-muted px-2 py-1">
              <span className="text-muted">{k}</span>
              <div className="mt-1 h-1 overflow-hidden rounded-full bg-border">
                <motion.div
                  className="h-full rounded-full bg-primary"
                  initial={{ width: 0 }}
                  animate={{ width: `${(Number(v) / 5) * 100}%` }}
                  transition={{ delay: 2.7 + i * 0.15, duration: 0.6 }}
                />
              </div>
            </div>
          ))}
        </div>
      </motion.div>
    </div>
  );
}

function FocusScene() {
  const [away, setAway] = useState(false);
  useEffect(() => {
    const a = setTimeout(() => setAway(true), 2000);
    const b = setTimeout(() => setAway(false), 3800);
    return () => {
      clearTimeout(a);
      clearTimeout(b);
    };
  }, []);
  return (
    <div className="flex h-full flex-col items-center justify-center gap-4">
      <div className="relative h-36 w-52 overflow-hidden rounded-xl border border-border bg-gradient-to-b from-surface-muted to-surface">
        {/* Illustrated demo user (no real camera on the landing page): head + shoulders that look away and back */}
        <svg viewBox="0 0 208 144" className="absolute inset-0 h-full w-full" aria-hidden>
          <motion.g animate={{ x: away ? 26 : 0, rotate: away ? 8 : 0 }} transition={{ duration: 0.5, ease: "easeInOut" }} style={{ originX: "104px", originY: "120px" }}>
            {/* shoulders */}
            <path d="M52 144 C56 116 76 104 104 104 C132 104 152 116 156 144 Z" className="fill-primary/25" />
            {/* neck */}
            <rect x="96" y="88" width="16" height="20" rx="6" fill="#d9b59a" />
            {/* head */}
            <ellipse cx="104" cy="66" rx="25" ry="30" fill="#e8c6aa" />
            {/* hair */}
            <path d="M79 62 C78 38 92 32 104 32 C118 32 131 40 129 62 C124 50 112 46 104 46 C94 46 84 50 79 62 Z" fill="#3b3532" />
            {/* eyes (blink) */}
            <motion.g animate={{ scaleY: [1, 1, 0.1, 1] }} transition={{ duration: 3, times: [0, 0.9, 0.95, 1], repeat: Infinity }} style={{ originY: "66px" }}>
              <ellipse cx={away ? 100 : 95} cy="66" rx="2.6" ry="3" fill="#2a2624" />
              <ellipse cx={away ? 120 : 113} cy="66" rx="2.6" ry="3" fill="#2a2624" />
            </motion.g>
            {/* smile */}
            <path d={away ? "M104 82 Q110 84 116 81" : "M97 81 Q104 86 111 81"} fill="none" stroke="#a5705a" strokeWidth="2" strokeLinecap="round" />
          </motion.g>
          {/* face guide oval */}
          <motion.ellipse
            cx="104" cy="68" rx="36" ry="44" fill="none" strokeWidth="2" strokeDasharray="6 5"
            animate={{ stroke: away ? "#c08a2b" : "#6b9e7d" }}
            transition={{ duration: 0.4 }}
          />
          {/* corner brackets */}
          {["M14 26 V14 H26", "M182 14 H194 V26", "M14 118 V130 H26", "M182 130 H194 V118"].map((d) => (
            <path key={d} d={d} fill="none" strokeWidth="2" strokeLinecap="round" className="stroke-muted" opacity="0.6" />
          ))}
        </svg>
        {/* Scanning line */}
        <motion.div
          aria-hidden
          className="absolute inset-x-0 h-8 bg-gradient-to-b from-transparent via-primary/15 to-transparent"
          animate={{ y: [-32, 144] }}
          transition={{ duration: 2.2, repeat: Infinity, ease: "linear" }}
        />
        <span className="absolute left-2 top-2 flex items-center gap-1 rounded-full bg-black/60 px-2 py-0.5 text-[10px] text-white">
          <span className="h-1.5 w-1.5 rounded-full bg-red-500" /> On device only
        </span>
        <span className="absolute bottom-2 right-2 rounded-full bg-black/60 px-2 py-0.5 text-[10px] text-white">
          {away ? "Looking away" : "Face centered"}
        </span>
      </div>
      <AnimatePresence mode="wait">
        <motion.div
          key={away ? "away" : "ok"}
          initial={{ opacity: 0, y: 6 }}
          animate={{ opacity: 1, y: 0 }}
          exit={{ opacity: 0, y: -6 }}
          className={cn(
            "flex items-center gap-1.5 rounded-full px-3 py-1 text-xs font-medium",
            away ? "bg-warning-soft text-warning" : "bg-success-soft text-success",
          )}
        >
          <Eye className="h-3.5 w-3.5" aria-hidden />
          {away ? "\"Please focus on the screen.\"" : "Focused · Only you · Lighting ok"}
        </motion.div>
      </AnimatePresence>
    </div>
  );
}

function AnalyticsScene() {
  const bars = [
    { label: "Quant", value: 82 },
    { label: "Logic", value: 64 },
    { label: "Verbal", value: 71 },
    { label: "DI", value: 45 },
    { label: "CS", value: 77 },
  ];
  return (
    <div className="flex h-full flex-col">
      <motion.div {...fadeUp(0)} className="flex items-center justify-between text-xs">
        <span className="flex items-center gap-1.5 font-medium">
          <BarChart3 className="h-3.5 w-3.5 text-primary" aria-hidden /> Accuracy by section
        </span>
        <span className="text-muted">Last 5 tests</span>
      </motion.div>
      <div className="mt-4 flex flex-1 items-end justify-between gap-3 border-b border-border pb-1">
        {bars.map((b, i) => (
          <div key={b.label} className="flex h-full flex-1 flex-col items-center justify-end gap-1">
            <motion.span {...fadeUp(0.6 + i * 0.1)} className="text-[10px] tabular-nums text-muted">
              {b.value}%
            </motion.span>
            <motion.div
              className={cn("w-full rounded-t-md", b.value < 60 ? "bg-warning" : "bg-primary")}
              initial={{ height: 0 }}
              animate={{ height: `${b.value}%` }}
              transition={{ duration: 0.7, delay: 0.15 + i * 0.1, ease: [0.22, 1, 0.36, 1] }}
            />
          </div>
        ))}
      </div>
      <div className="mt-1 flex justify-between gap-3 text-[10px] text-muted">
        {bars.map((b) => (
          <span key={b.label} className="flex-1 text-center">{b.label}</span>
        ))}
      </div>
      <motion.p {...fadeUp(1.2)} className="mt-3 rounded-lg bg-warning-soft px-3 py-1.5 text-xs text-warning">
        Weak topic found: Data interpretation · 45%
      </motion.p>
    </div>
  );
}
