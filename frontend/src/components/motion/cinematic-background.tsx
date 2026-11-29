"use client";

// Landing/auth background: a slow, cinematic "loading screen" sequence (original design; GTA V only as mood reference).
// One SCENES array is the single source of truth: logo/photo, accent, caption, duration, camera move and backdrop all
// change together. Logos are shown BIG and CENTERED; Amazon and NVIDIA use a full-screen photo.
// NVIDIA (keynote photo) opens the sequence as the long hero scene (13 s); the other companies follow.
//
// Assets (see public/brand-logos/ATTRIBUTION.md):
//   public/brand-logos/dark/{tcs,nvidia,google,accenture,amazon,infosys,microsoft,cognizant,deloitte,wipro,capgemini,
//   hcltech,godrej}.png  - transparent, dark-mode versions (black/grey lettering switched to off-white, brand colours kept)
//   public/people/nvidia-keynote.webp, public/people/amazon-stage.webp  - photos supplied by the site owner
// A missing logo falls back to the company name in plain type (no fake logo is ever drawn).
// Palette: charcoal / warm grey / muted brand accents - no neon, no glow outlines.

import { AnimatePresence, motion, useReducedMotion, type TargetAndTransition } from "motion/react";
import Image from "next/image";
import { useEffect, useState } from "react";

type Backdrop = "streaks" | "arcs" | "gpu";
type Move = { from: TargetAndTransition; to: TargetAndTransition };
type Asset = { src: string; w: number; h: number; focusX?: number }; // focusX: where the subject's face is (0..1 across the photo)

type Scene = {
  id: string;
  name: string;
  logo: Asset;
  photo?: Asset; // centered art panel instead of the big logo
  caption: string;
  accent: string; // muted HSL: light wash, backdrop lines, progress bar
  seconds: number;
  move: Move;
  backdrop: Backdrop;
};

// GTA V loading-screen style camera: every scene slowly drifts and/or zooms (linear, transform only).
// Pans stay inside the overscan so no edge ever shows.
const ZOOM_IN: Move = { from: { scale: 1.0 }, to: { scale: 1.18 } };
const ZOOM_OUT: Move = { from: { scale: 1.2 }, to: { scale: 1.02 } };
const PAN_RIGHT: Move = { from: { scale: 1.12, x: "-7%" }, to: { scale: 1.12, x: "7%" } };
const PAN_LEFT: Move = { from: { scale: 1.12, x: "7%" }, to: { scale: 1.12, x: "-7%" } };
const DRIFT_UP_RIGHT: Move = { from: { scale: 1.06, x: "-5%", y: "3%" }, to: { scale: 1.16, x: "5%", y: "-3%" } };
const DRIFT_DOWN_LEFT: Move = { from: { scale: 1.16, x: "5%", y: "-3%" }, to: { scale: 1.06, x: "-5%", y: "3%" } };
const LOGO_SECONDS = 6;

const logo = (id: string, w: number, h: number): Asset => ({ src: `/brand-logos/dark/${id}.png`, w, h });

export const SCENES: Scene[] = [
  {
    id: "nvidia", name: "NVIDIA", logo: logo("nvidia", 951, 176), photo: { src: "/people/nvidia-keynote.webp", w: 735, h: 490, focusX: 0.65 },
    caption: "AI features powered through NVIDIA services", accent: "hsl(84 30% 42%)", seconds: 13,
    move: { from: { scale: 1.18, x: "2%", y: "1%" }, to: { scale: 1.02, x: "-2%", y: "-1%" } }, backdrop: "gpu",
  },
  { id: "tcs", name: "TCS", logo: logo("tcs", 890, 274), caption: "TCS NQT-style practice", accent: "hsl(213 32% 48%)", seconds: LOGO_SECONDS, move: ZOOM_IN, backdrop: "streaks" },
  { id: "google", name: "Google", logo: logo("google", 952, 314), caption: "Google online-assessment-style practice", accent: "hsl(210 28% 50%)", seconds: LOGO_SECONDS, move: PAN_RIGHT, backdrop: "arcs" },
  { id: "accenture", name: "Accenture", logo: logo("accenture", 946, 250), caption: "Accenture-style cognitive & technical practice", accent: "hsl(276 22% 46%)", seconds: LOGO_SECONDS, move: DRIFT_UP_RIGHT, backdrop: "streaks" },
  {
    id: "amazon", name: "Amazon", logo: logo("amazon", 960, 290), photo: { src: "/people/amazon-stage.webp", w: 1200, h: 800 },
    caption: "Amazon SDE OA-style practice", accent: "hsl(32 38% 46%)", seconds: LOGO_SECONDS, move: PAN_LEFT, backdrop: "arcs",
  },
  { id: "infosys", name: "Infosys", logo: logo("infosys", 945, 370), caption: "Infosys-style online test practice", accent: "hsl(205 30% 46%)", seconds: LOGO_SECONDS, move: ZOOM_OUT, backdrop: "arcs" },
  { id: "microsoft", name: "Microsoft", logo: logo("microsoft", 960, 205), caption: "Microsoft OA-style practice", accent: "hsl(196 24% 46%)", seconds: LOGO_SECONDS, move: DRIFT_DOWN_LEFT, backdrop: "arcs" },
  { id: "cognizant", name: "Cognizant", logo: logo("cognizant", 960, 172), caption: "Cognizant GenC-style practice", accent: "hsl(222 30% 46%)", seconds: LOGO_SECONDS, move: PAN_RIGHT, backdrop: "streaks" },
  { id: "deloitte", name: "Deloitte", logo: logo("deloitte", 954, 179), caption: "Deloitte NLA-style practice", accent: "hsl(100 22% 40%)", seconds: LOGO_SECONDS, move: ZOOM_IN, backdrop: "arcs" },
  { id: "wipro", name: "Wipro", logo: logo("wipro", 960, 756), caption: "Wipro Elite NTH-style practice", accent: "hsl(250 20% 48%)", seconds: LOGO_SECONDS, move: PAN_LEFT, backdrop: "arcs" },
  { id: "capgemini", name: "Capgemini", logo: logo("capgemini", 948, 212), caption: "Capgemini-style online test practice", accent: "hsl(200 30% 46%)", seconds: LOGO_SECONDS, move: DRIFT_UP_RIGHT, backdrop: "streaks" },
  { id: "hcltech", name: "HCLTech", logo: logo("hcltech", 960, 176), caption: "HCLTech-style online test practice", accent: "hsl(226 26% 48%)", seconds: LOGO_SECONDS, move: ZOOM_OUT, backdrop: "arcs" },
  { id: "godrej", name: "Godrej", logo: logo("godrej", 953, 457), caption: "Godrej-style aptitude practice", accent: "hsl(340 22% 44%)", seconds: LOGO_SECONDS, move: DRIFT_DOWN_LEFT, backdrop: "arcs" },
];

const FADE = 1.0; // crossfade seconds (scenes overlap this long)
const TOTAL = SCENES.reduce((s, x) => s + x.seconds, 0);

// photoFocusX: on wide screens, slide photos so the subject's face sits at this fraction of the width
// (the landing page uses it to put Jensen in the gap between the headline and the guide card).
export function CinematicBackground({ className = "", photoFocusX }: { className?: string; photoFocusX?: number }) {
  const reduce = useReducedMotion();
  const [index, setIndex] = useState(0);
  // Reduced motion: one calm static scene, no cycling, no camera movement.
  const scene = SCENES[reduce ? 0 : index];

  useEffect(() => {
    if (reduce) return;
    const t = window.setTimeout(() => setIndex((i) => (i + 1) % SCENES.length), SCENES[index].seconds * 1000);
    return () => window.clearTimeout(t);
  }, [index, reduce]);

  return (
    <div aria-hidden className={`pointer-events-none absolute inset-0 -z-20 overflow-hidden bg-[#0d0e10] ${className}`}>
      {/* no initial={false} here: the first scene (NVIDIA) must also run its camera move on page load */}
      <AnimatePresence>
        <SceneView key={scene.id} scene={scene} still={!!reduce} photoFocusX={photoFocusX} />
      </AnimatePresence>

      {/* film treatment: grain + very light scanlines + vignette (static layers) */}
      <div className="cine-grain absolute inset-0 opacity-[0.07] mix-blend-overlay" />
      <div
        className="absolute inset-0 opacity-[0.04]"
        style={{ backgroundImage: "repeating-linear-gradient(to bottom, #fff 0 1px, transparent 1px 3px)" }}
      />
      <div
        className="absolute inset-0"
        style={{ background: "radial-gradient(ellipse 90% 80% at 50% 48%, transparent 45%, rgba(6,7,8,0.85) 100%)" }}
      />
      {/* calm the hero-text side a little so copy stays readable over the centered art */}
      <div
        className="absolute inset-0"
        style={{ background: "linear-gradient(90deg, rgba(10,11,13,0.62) 0%, rgba(10,11,13,0.25) 38%, transparent 55%, rgba(10,11,13,0.2) 100%)" }}
      />

      {/* caption + progress timeline, synced to the active scene */}
      <div className="absolute inset-x-4 bottom-4 sm:inset-x-8 sm:bottom-6">
        <AnimatePresence mode="wait" initial={false}>
          <motion.p
            key={scene.id}
            className="mb-2 text-[11px] font-medium uppercase tracking-[0.28em] text-[#c9c3b8]/75"
            initial={{ opacity: 0, y: 4 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -4 }}
            transition={{ duration: 0.5 }}
          >
            {scene.caption}
          </motion.p>
        </AnimatePresence>
        {!reduce && <Timeline index={index} />}
      </div>
    </div>
  );
}

function Timeline({ index }: { index: number }) {
  return (
    <div className="flex h-[3px] w-full max-w-xl gap-1">
      {SCENES.map((s, i) => (
        <div key={s.id} className="relative h-full overflow-hidden rounded-full bg-white/10" style={{ flexGrow: s.seconds / TOTAL }}>
          {i < index && <div className="absolute inset-0 bg-[#c9c3b8]/45" />}
          {i === index && (
            <motion.div
              key={`fill-${index}`}
              className="absolute inset-0 origin-left"
              style={{ background: s.accent }}
              initial={{ scaleX: 0 }}
              animate={{ scaleX: 1 }}
              transition={{ duration: s.seconds, ease: "linear" }}
            />
          )}
        </div>
      ))}
    </div>
  );
}

function SceneView({ scene, still, photoFocusX }: { scene: Scene; still: boolean; photoFocusX?: number }) {
  return (
    <motion.div
      className="absolute inset-0"
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      exit={{ opacity: 0 }}
      transition={{ duration: FADE, ease: "easeInOut" }}
    >
      <div
        className="absolute inset-0"
        style={{ background: `radial-gradient(ellipse 55% 50% at 50% 46%, color-mix(in srgb, ${scene.accent} 34%, transparent), transparent 72%), linear-gradient(160deg, #15161a 0%, #0d0e10 60%, #121316 100%)` }}
      />
      <BackdropArt kind={scene.backdrop} accent={scene.accent} />

      {/* slow camera move on the centered art (transform only) */}
      <motion.div
        className="absolute inset-0 flex items-center justify-center px-4"
        initial={still ? false : scene.move.from}
        animate={still ? undefined : scene.move.to}
        transition={{ duration: scene.seconds + FADE, ease: "linear" }}
      >
        {scene.photo ? <PhotoPanel scene={scene} photo={scene.photo} focusX={photoFocusX} /> : <BigLogo scene={scene} />}
      </motion.div>
    </motion.div>
  );
}

// Large centered logo with a soft drop shadow (no glow).
function BigLogo({ scene }: { scene: Scene }) {
  const [failed, setFailed] = useState(false);
  const tall = scene.logo.h / scene.logo.w > 0.45; // stacked logos (Wipro, Godrej) get less width
  if (failed) {
    return <span className="text-6xl font-semibold tracking-tight text-[#ece8e1]/80 sm:text-8xl">{scene.name}</span>;
  }
  return (
    <Image
      src={scene.logo.src}
      alt=""
      width={scene.logo.w}
      height={scene.logo.h}
      sizes="(min-width: 1024px) 760px, 88vw"
      className={`h-auto ${tall ? "w-[min(62vw,440px)]" : "w-[min(88vw,760px)]"} max-w-[72%] max-h-[42vh] object-contain opacity-45`}
      style={{ filter: "drop-shadow(0 24px 40px rgba(0,0,0,0.55))" }}
      onError={() => setFailed(true)}
    />
  );
}

// Full-screen photo: covers the whole background (slightly oversized so the slow camera move never shows an
// edge), graded darker so the page content stays readable. The film vignette on top softens the edges.
function PhotoPanel({ scene, photo, focusX }: { scene: Scene; photo: Asset; focusX?: number }) {
  // Wide screens + a requested focus: make the photo 145% wide and shift it so photo.focusX lands at focusX.
  const W = 1.45;
  const shift = focusX !== undefined && photo.focusX !== undefined ? photo.focusX * W - focusX : null;
  const style = shift === null ? undefined : ({ "--pl": `${-shift * 100}%`, "--pw": `${W * 100}%` } as React.CSSProperties);
  return (
    <div
      className={`absolute -inset-[6%] ${shift === null ? "" : "lg:right-auto lg:left-[var(--pl)] lg:w-[var(--pw)]"}`}
      style={style}
    >
      <Image
        src={photo.src}
        alt=""
        fill
        priority={scene.id === SCENES[0].id}
        sizes="100vw"
        className="object-cover"
        style={{ objectPosition: "62% 30%", filter: "brightness(0.55) contrast(1.05) saturate(0.9)" }}
      />
      {/* muted brand-colour edge light */}
      <div
        className="absolute inset-0"
        style={{ background: `radial-gradient(ellipse 80% 70% at 50% 50%, transparent 55%, color-mix(in srgb, ${scene.accent} 18%, transparent) 100%)` }}
      />
    </div>
  );
}

// Quiet, scene-specific backdrop art (static).
function BackdropArt({ kind, accent }: { kind: Backdrop; accent: string }) {
  const line = `color-mix(in srgb, ${accent} 45%, transparent)`;
  if (kind === "gpu") {
    return (
      <svg className="absolute inset-0 h-full w-full" viewBox="0 0 1000 600" preserveAspectRatio="xMidYMid slice">
        {["M0 110 H260 L300 150 H420", "M0 470 H200 L240 430 H330", "M1000 90 H780 L740 130 H610", "M1000 520 H820 L780 480 H660"].map((d) => (
          <path key={d} d={d} fill="none" stroke={line} strokeWidth="1.5" />
        ))}
      </svg>
    );
  }
  if (kind === "arcs") {
    return (
      <svg className="absolute inset-0 h-full w-full opacity-60" viewBox="0 0 1000 600" preserveAspectRatio="xMidYMid slice">
        {[170, 240, 310, 380].map((r) => (
          <circle key={r} cx="500" cy="290" r={r} fill="none" stroke={line} strokeWidth="1" />
        ))}
      </svg>
    );
  }
  // streaks: soft diagonal light bands
  return (
    <div
      className="absolute inset-0 opacity-70"
      style={{
        background: `repeating-linear-gradient(115deg, transparent 0 140px, color-mix(in srgb, ${accent} 16%, transparent) 140px 150px, transparent 150px 320px)`,
        maskImage: "radial-gradient(ellipse 60% 60% at 50% 50%, black, transparent 80%)",
        WebkitMaskImage: "radial-gradient(ellipse 60% 60% at 50% 50%, black, transparent 80%)",
      }}
    />
  );
}
