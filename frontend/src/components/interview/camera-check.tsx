"use client";

import { Camera, CameraOff, Eye, Lightbulb, Users } from "lucide-react";
import { forwardRef, useEffect, useImperativeHandle, useRef, useState } from "react";
import { Alert, Button } from "@/components/ui";
import { cn } from "@/lib/utils";

// Face landmark model from Google's official MediaPipe model storage (loaded only after consent).
const MODEL_URL =
  "https://storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/1/face_landmarker.task";

// MediaPipe's WASM prints an informational line through console.error, which the
// Next.js dev overlay shows as an error. Drop only that exact informational message.
let consoleFiltered = false;
function filterTfliteInfo() {
  if (consoleFiltered || typeof console === "undefined") return;
  consoleFiltered = true;
  const original = console.error.bind(console);
  console.error = (...args: unknown[]) => {
    if (typeof args[0] === "string" && /^INFO: .*TensorFlow Lite/.test(args[0])) return;
    original(...args);
  };
}

export type CameraSummary = {
  samples: number;
  face_visible_ratio: number;
  multiple_faces_ratio: number;
  face_centered_ratio: number;
  low_light_ratio: number;
  looking_away_ratio: number;
  interruptions: number;
  focus_reminders: number;
  duration_seconds: number;
};

export type FocusIssue = "no_face" | "multiple_faces" | "looking_away";
export type FocusAlert = { kind: FocusIssue; message: string } | null;

const ISSUES: Record<FocusIssue, { afterMs: number; message: string }> = {
  no_face: { afterMs: 3000, message: "I can't see you. Please come back in front of the camera." },
  multiple_faces: { afterMs: 2000, message: "More than one person is in view. Please make sure you are alone for the interview." },
  looking_away: { afterMs: 3000, message: "Please focus on the screen." },
};
const VOICE_COOLDOWN_MS = 10_000;

type Counters = {
  samples: number;
  visible: number;
  multiple: number;
  centered: number;
  lowLight: number;
  away: number;
  interruptions: number;
  reminders: number;
  start: number;
};
type Live = { faces: number; centered: boolean; lowLight: boolean; lookingAway: boolean; ready: boolean };

/**
 * Camera monitor. Everything runs in this browser:
 * - Observes only: face visible, number of faces, head direction, framing, lighting.
 * - Strict mode gives spoken + on-screen focus reminders when an issue lasts a few seconds.
 * - Does NOT infer emotion, honesty, personality or cheating, and is never used in any score.
 * - No frames, images or landmarks leave the device; only summary numbers (getSummary).
 */
export type CameraHandle = { getSummary: () => CameraSummary | null; stop: () => void; start: () => void };

export const CameraCheck = forwardRef<
  CameraHandle,
  {
    autoStart?: boolean;
    strict?: boolean;
    muteVoice?: boolean;
    onAlert?: (alert: FocusAlert) => void;
    onActiveChange?: (on: boolean) => void;
    /** "panel": preview + buttons (side panel). "tile": full-size video-call tile, controls live elsewhere. */
    variant?: "panel" | "tile";
    label?: string;
  }
>(function CameraCheck(
  { autoStart = false, strict = false, muteVoice = false, onAlert, onActiveChange, variant = "panel", label = "You" },
  ref,
) {
  const video = useRef<HTMLVideoElement>(null);
  const canvas = useRef<HTMLCanvasElement>(null);
  const [on, setOn] = useState(false);
  const [overlay, setOverlay] = useState(false);
  const [status, setStatus] = useState<string | null>(null);
  const [live, setLive] = useState<Live>({ faces: 0, centered: false, lowLight: false, lookingAway: false, ready: false });
  const counters = useRef<Counters | null>(null);
  const stream = useRef<MediaStream | null>(null);
  const loop = useRef<number | null>(null);
  // Latest props for the detection loop (avoids restarting the camera on every change).
  const opts = useRef({ overlay, strict, muteVoice, onAlert });
  useEffect(() => {
    opts.current = { overlay, strict, muteVoice, onAlert };
  });

  function stop() {
    if (loop.current) clearTimeout(loop.current);
    loop.current = null;
    stream.current?.getTracks().forEach((t) => t.stop());
    stream.current = null;
    setOn(false);
    opts.current.onAlert?.(null);
  }

  useEffect(() => {
    onActiveChange?.(on);
  }, [on, onActiveChange]);

  useImperativeHandle(ref, () => ({
    stop,
    start: () => {
      if (!stream.current) start();
    },
    getSummary() {
      const c = counters.current;
      if (!c || c.samples === 0) return null;
      const r = (n: number) => Math.round((n / c.samples) * 1000) / 1000;
      return {
        samples: c.samples,
        face_visible_ratio: r(c.visible),
        multiple_faces_ratio: r(c.multiple),
        face_centered_ratio: r(c.centered),
        low_light_ratio: r(c.lowLight),
        looking_away_ratio: r(c.away),
        interruptions: c.interruptions,
        focus_reminders: c.reminders,
        duration_seconds: Math.round((Date.now() - c.start) / 1000),
      };
    },
  }));

  async function start() {
    setStatus(null);
    filterTfliteInfo();
    try {
      stream.current = await navigator.mediaDevices.getUserMedia({ video: { width: 640, height: 480 } });
    } catch {
      setStatus("Camera permission was denied or no camera was found. The interview continues without it.");
      return;
    }
    const v = video.current!;
    v.srcObject = stream.current;
    await v.play();
    setOn(true);
    counters.current ??= { samples: 0, visible: 0, multiple: 0, centered: 0, lowLight: 0, away: 0, interruptions: 0, reminders: 0, start: Date.now() };

    let landmarker: import("@mediapipe/tasks-vision").FaceLandmarker | null = null;
    try {
      const vision = await import("@mediapipe/tasks-vision");
      const fileset = await vision.FilesetResolver.forVisionTasks("/mediapipe/wasm");
      landmarker = await vision.FaceLandmarker.createFromOptions(fileset, {
        baseOptions: { modelAssetPath: MODEL_URL },
        runningMode: "VIDEO",
        numFaces: 3,
        outputFaceBlendshapes: false, // expression data is never used
      });
    } catch {
      setStatus("Face detection could not load (offline or blocked). Only the lighting check is active.");
    }
    if (!stream.current) return; // stopped while loading

    const small = document.createElement("canvas");
    small.width = 32;
    small.height = 24;
    const sctx = small.getContext("2d", { willReadFrequently: true })!;

    // Issue tracking: an issue must persist before we remind (avoids nagging on a quick glance).
    let issue: FocusIssue | null = null;
    let issueSince = 0;
    let alerted = false;
    let lastSpoken = 0;

    const tick = () => {
      if (!stream.current || !counters.current) return;
      const c = counters.current;
      const now = Date.now();

      // Lighting: average luminance of a tiny downscaled frame (pixels never leave this function).
      sctx.drawImage(v, 0, 0, 32, 24);
      const px = sctx.getImageData(0, 0, 32, 24).data;
      let lum = 0;
      for (let i = 0; i < px.length; i += 4) lum += 0.2126 * px[i] + 0.7152 * px[i + 1] + 0.0722 * px[i + 2];
      const lowLight = lum / (px.length / 4) < 60;

      let faces = 0;
      let centered = false;
      let lookingAway = false;
      const ctx = canvas.current?.getContext("2d");
      if (ctx && canvas.current) {
        canvas.current.width = v.videoWidth;
        canvas.current.height = v.videoHeight;
        ctx.clearRect(0, 0, v.videoWidth, v.videoHeight);
      }
      if (landmarker) {
        const res = landmarker.detectForVideo(v, performance.now());
        faces = res.faceLandmarks.length;
        if (faces >= 1) {
          const pts = res.faceLandmarks[0];
          const xs = pts.map((p) => p.x);
          const ys = pts.map((p) => p.y);
          const cx = (Math.min(...xs) + Math.max(...xs)) / 2;
          const cy = (Math.min(...ys) + Math.max(...ys)) / 2;
          const width = Math.max(...xs) - Math.min(...xs);
          centered = Math.abs(cx - 0.5) < 0.18 && Math.abs(cy - 0.45) < 0.22 && width > 0.18 && width < 0.75;
          // Head direction from geometry: nose tip (1) between the cheeks (234, 454)
          // and between forehead (10) and chin (152). ~0.5 means facing the camera.
          const nose = pts[1];
          const yaw = (nose.x - pts[234].x) / (pts[454].x - pts[234].x || 1);
          const pitch = (nose.y - pts[10].y) / (pts[152].y - pts[10].y || 1);
          lookingAway = yaw < 0.25 || yaw > 0.75 || pitch < 0.3 || pitch > 0.75;
          if (opts.current.overlay && ctx) {
            ctx.fillStyle = "rgba(125,149,255,0.85)";
            for (const face of res.faceLandmarks)
              for (let i = 0; i < face.length; i += 4) ctx.fillRect(face[i].x * v.videoWidth, face[i].y * v.videoHeight, 2, 2);
          }
        }
      }

      c.samples += 1;
      if (faces >= 1) c.visible += 1;
      if (faces > 1) c.multiple += 1;
      if (centered) c.centered += 1;
      if (lowLight) c.lowLight += 1;
      if (lookingAway) c.away += 1;

      if (landmarker) {
        const current: FocusIssue | null =
          faces === 0 ? "no_face" : faces > 1 ? "multiple_faces" : lookingAway ? "looking_away" : null;
        if (current !== issue) {
          if (issue && alerted) opts.current.onAlert?.(null);
          if (issue === "no_face" && alerted) c.interruptions += 1;
          issue = current;
          issueSince = now;
          alerted = false;
        } else if (issue && !alerted && now - issueSince >= ISSUES[issue].afterMs) {
          alerted = true;
          if (opts.current.strict) {
            c.reminders += 1;
            opts.current.onAlert?.({ kind: issue, message: ISSUES[issue].message });
            const synth = typeof window !== "undefined" ? window.speechSynthesis : undefined;
            if (synth && !opts.current.muteVoice && !synth.speaking && now - lastSpoken > VOICE_COOLDOWN_MS) {
              lastSpoken = now;
              const u = new SpeechSynthesisUtterance(ISSUES[issue].message);
              u.rate = 1;
              synth.speak(u);
            }
          }
        }
      }
      setLive({ faces, centered, lowLight, lookingAway, ready: !!landmarker });
      loop.current = window.setTimeout(tick, 400);
    };
    tick();
  }

  useEffect(() => {
    // Start the camera once when consent was given for this interview.
    if (autoStart) start();
    return () => stop();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const chips = [
    { icon: Eye, label: live.faces === 0 ? "Face not visible" : live.lookingAway ? "Looking away" : "Focused", ok: live.faces >= 1 && !live.lookingAway },
    { icon: Users, label: live.faces > 1 ? `${live.faces} people in view` : "Only you", ok: live.faces <= 1 },
    { icon: Lightbulb, label: live.lowLight ? "Low light" : "Lighting ok", ok: !live.lowLight },
  ];

  if (variant === "tile") {
    return (
      <div className="relative h-full w-full overflow-hidden bg-neutral-900">
        <video
          ref={video}
          muted
          playsInline
          className={cn("h-full w-full -scale-x-100 object-cover", !on && "invisible")}
          aria-label="Your camera"
        />
        <canvas ref={canvas} className="pointer-events-none absolute inset-0 h-full w-full -scale-x-100" aria-hidden />
        {!on && (
          <div className="absolute inset-0 flex flex-col items-center justify-center gap-3 p-4 text-center text-neutral-300">
            <span className="flex h-16 w-16 items-center justify-center rounded-full bg-neutral-700 text-xl font-semibold text-white">
              {label.slice(0, 1).toUpperCase()}
            </span>
            <span className="text-sm">{status ?? "Camera is off"}</span>
          </div>
        )}
        <span className="absolute bottom-2 left-2 rounded bg-black/60 px-2 py-0.5 text-xs text-white">{label}</span>
        {on && live.ready && (
          <ul className="absolute right-2 top-2 flex flex-col items-end gap-1" aria-live="polite">
            {chips.map(({ icon: Icon, label: chip, ok }) => (
              <li
                key={chip}
                className={cn(
                  "inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-[11px] font-medium backdrop-blur",
                  ok ? "bg-black/50 text-emerald-300" : "bg-amber-500/90 text-black",
                )}
              >
                <Icon className="h-3 w-3" aria-hidden /> {chip}
              </li>
            ))}
          </ul>
        )}
        {on && (
          <label className="absolute bottom-2 right-2 flex items-center gap-1.5 rounded bg-black/60 px-2 py-0.5 text-[11px] text-white">
            <input type="checkbox" checked={overlay} onChange={(e) => setOverlay(e.target.checked)} /> Landmarks
          </label>
        )}
      </div>
    );
  }

  return (
    <div className="space-y-3">
      <div className={cn("relative aspect-video w-full overflow-hidden rounded-lg border border-border bg-black", !on && "hidden")}>
        <video ref={video} muted playsInline className="h-full w-full -scale-x-100 object-cover" aria-label="Your camera preview" />
        <canvas ref={canvas} className="pointer-events-none absolute inset-0 h-full w-full -scale-x-100" aria-hidden />
        <span className="absolute left-2 top-2 flex items-center gap-1.5 rounded-full bg-black/60 px-2 py-0.5 text-[11px] text-white">
          <span className="h-1.5 w-1.5 rounded-full bg-red-500" aria-hidden /> Live · on device only
        </span>
      </div>
      {on && live.ready && (
        <ul className="flex flex-wrap gap-1.5" aria-live="polite">
          {chips.map(({ icon: Icon, label, ok }) => (
            <li
              key={label}
              className={cn(
                "inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-xs",
                ok ? "bg-success-soft text-success" : "bg-warning-soft text-warning",
              )}
            >
              <Icon className="h-3 w-3" aria-hidden /> {label}
            </li>
          ))}
        </ul>
      )}
      {on && !live.ready && !status && <p className="text-xs text-muted">Starting face detection...</p>}
      <div className="flex flex-wrap items-center gap-3">
        {on ? (
          <Button type="button" variant="secondary" size="sm" onClick={stop}><CameraOff className="h-4 w-4" aria-hidden /> Turn off camera</Button>
        ) : (
          <Button type="button" variant="secondary" size="sm" onClick={start}><Camera className="h-4 w-4" aria-hidden /> Start camera</Button>
        )}
        {on && (
          <label className="flex items-center gap-2 text-xs text-muted">
            <input type="checkbox" checked={overlay} onChange={(e) => setOverlay(e.target.checked)} /> Landmark overlay
          </label>
        )}
      </div>
      {status && <Alert tone="warning">{status}</Alert>}
    </div>
  );
});
