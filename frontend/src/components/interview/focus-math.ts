// ===== Yeh file kya karti hai =====
// Camera ke face landmarks se: sir kitna ghooma (yaw), upar/neeche (pitch), aankhein kidhar (gaze).
// Sab browser me chalta hai; koi image/landmark bahar nahi jaata. Pure functions, isliye test ho sakte hain.

export type Pt = { x: number; y: number };
export type Pose = { yaw: number; pitch: number; gaze: number | null };
export type AwayReason = "head_turned" | "head_down" | "head_up" | "eyes_away";

// MediaPipe FaceMesh landmark ids.
const NOSE = 1, CHEEK_R = 234, CHEEK_L = 454, FOREHEAD = 10, CHIN = 152;
// Iris centres exist only in the 478-point model (468 = one eye, 473 = the other).
const EYE_A = { iris: 468, outer: 33, inner: 133 };
const EYE_B = { iris: 473, outer: 263, inner: 362 };

const ratio = (v: number, a: number, b: number) => (v - a) / (b - a || 1e-6);

/** ~0.5 for each value means "facing the camera". */
export function poseFromLandmarks(pts: Pt[]): Pose {
  const yaw = ratio(pts[NOSE].x, pts[CHEEK_R].x, pts[CHEEK_L].x);
  const pitch = ratio(pts[NOSE].y, pts[FOREHEAD].y, pts[CHIN].y);
  let gaze: number | null = null;
  if (pts.length >= 478) {
    // Iris position between the two eye corners, averaged over both eyes (direction-safe).
    const one = (e: typeof EYE_A) => ratio(pts[e.iris].x, pts[e.outer].x, pts[e.inner].x);
    const a = one(EYE_A);
    const b = 1 - one(EYE_B); // the other eye's corners are mirrored
    gaze = (a + b) / 2;
  }
  return { yaw, pitch, gaze };
}

const median = (xs: number[]) => {
  const s = [...xs].sort((p, q) => p - q);
  return s.length ? s[Math.floor(s.length / 2)] : 0.5;
};

// How far from YOUR normal position counts as "away" (ratio units; ~0.13 yaw is roughly a 15-20 degree turn).
export const LIMITS = { yaw: 0.13, pitchDown: 0.12, pitchUp: 0.14, gaze: 0.16 };
// Absolute safety net, used before calibration and for extreme poses.
const HARD = { yaw: [0.22, 0.78], pitch: [0.25, 0.8] } as const;

/**
 * Learns the user's normal (camera-facing) pose from the first frames, then reports when the head or eyes
 * move clearly away from it. A laptop camera sits above the screen, so "normal" is rarely exactly 0.5 -
 * comparing with the user's own baseline is what makes small turns detectable without false alarms.
 */
export class FocusTracker {
  private samples: Pose[] = [];
  private base: Pose | null = null;
  private readonly needed: number;

  /** needed = frames used to learn the normal pose (6 frames x 400 ms ~ 2.4 s). */
  constructor(needed = 6) {
    this.needed = needed;
  }

  get calibrated() {
    return this.base !== null;
  }

  get baseline() {
    return this.base;
  }

  reset() {
    this.samples = [];
    this.base = null;
  }

  /** Returns why the user is looking away, or null when focused (or still calibrating and not extreme). */
  update(p: Pose): AwayReason | null {
    const hard = p.yaw < HARD.yaw[0] || p.yaw > HARD.yaw[1] ? "head_turned"
      : p.pitch > HARD.pitch[1] ? "head_down"
      : p.pitch < HARD.pitch[0] ? "head_up"
      : null;
    if (!this.base) {
      // Only roughly camera-facing frames may become the baseline.
      if (!hard) this.samples.push(p);
      if (this.samples.length >= this.needed) {
        const gazes = this.samples.map((s) => s.gaze).filter((g): g is number => g !== null);
        this.base = {
          yaw: median(this.samples.map((s) => s.yaw)),
          pitch: median(this.samples.map((s) => s.pitch)),
          gaze: gazes.length ? median(gazes) : null,
        };
      }
      return hard;
    }
    if (hard) return hard;
    const d = this.delta(p);
    if (Math.abs(d.yaw) > LIMITS.yaw) return "head_turned";
    if (d.pitch > LIMITS.pitchDown) return "head_down";
    if (d.pitch < -LIMITS.pitchUp) return "head_up";
    if (d.gaze !== null && Math.abs(d.gaze) > LIMITS.gaze) return "eyes_away";
    return null;
  }

  delta(p: Pose): Pose {
    const b = this.base ?? { yaw: 0.5, pitch: 0.5, gaze: 0.5 };
    return {
      yaw: p.yaw - b.yaw,
      pitch: p.pitch - b.pitch,
      gaze: p.gaze !== null && b.gaze !== null ? p.gaze - b.gaze : null,
    };
  }
}

export const AWAY_MESSAGES: Record<AwayReason, string> = {
  head_turned: "You are looking away. Please pay attention and look at the screen.",
  head_down: "You are looking down. Please focus on the screen.",
  head_up: "Please look back at the screen and stay focused.",
  eyes_away: "Your eyes are off the screen. Please pay attention.",
};
