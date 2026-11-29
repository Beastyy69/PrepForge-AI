"use client";

import { Mic, MicOff, Square } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { Alert, Button } from "@/components/ui";
import { api, errorMessage } from "@/lib/api";

const SILENCE_WARN_SECONDS = 8; // no sound at all yet -> mic may be muted
const SILENCE_STOP_SECONDS = 4; // after you have spoken, this much quiet ends the answer (hands-free)
const COUNTDOWN_SECONDS = 3;

/**
 * Records one answer with MediaRecorder, then sends it for BATCH transcription (not streaming).
 *
 * Hands-free mode: when `ready` turns true for a new `armKey` (a new question, after the interviewer has
 * finished speaking) a short countdown runs and the mic opens by itself. It closes when the candidate stops
 * talking or when `maxSeconds` is reached. The button still starts/stops the mic manually at any time.
 */
export function VoiceRecorder({
  onTranscript,
  onRecordingStart,
  onRecordingChange,
  disabled,
  handsFree = false,
  ready = false,
  armKey,
  maxSeconds = 120,
}: {
  onTranscript: (text: string, durationSeconds: number) => void;
  onRecordingStart?: () => void;
  onRecordingChange?: (recording: boolean) => void;
  disabled?: boolean;
  handsFree?: boolean;
  ready?: boolean;
  armKey?: string | number;
  maxSeconds?: number;
}) {
  const [state, setState] = useState<"idle" | "countdown" | "recording" | "transcribing">("idle");
  const [countdown, setCountdown] = useState(COUNTDOWN_SECONDS);
  const [seconds, setSeconds] = useState(0);
  const [level, setLevel] = useState(0);
  const [silent, setSilent] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const recorder = useRef<MediaRecorder | null>(null);
  const stream = useRef<MediaStream | null>(null);
  const chunks = useRef<Blob[]>([]);
  const started = useRef(0);
  const timer = useRef<ReturnType<typeof setInterval> | null>(null);
  const audioCtx = useRef<AudioContext | null>(null);
  const discard = useRef(false);
  const armedFor = useRef<string | number | undefined>(undefined); // question the mic already opened for
  const limit = useRef(maxSeconds);
  const auto = useRef(handsFree);
  useEffect(() => {
    limit.current = maxSeconds;
    auto.current = handsFree;
  }, [maxSeconds, handsFree]);

  function cleanup() {
    if (timer.current) clearInterval(timer.current);
    timer.current = null;
    stream.current?.getTracks().forEach((t) => t.stop());
    stream.current = null;
    audioCtx.current?.close().catch(() => undefined);
    audioCtx.current = null;
  }
  useEffect(() => cleanup, []);

  // Hands-free: new question + interviewer done speaking -> countdown -> mic opens.
  useEffect(() => {
    if (!handsFree || !ready || disabled || armKey === undefined || armedFor.current === armKey) return;
    if (state !== "idle" && state !== "countdown") return;
    // eslint-disable-next-line react-hooks/set-state-in-effect -- countdown driven by props
    setState("countdown");
    setCountdown(COUNTDOWN_SECONDS);
    let left = COUNTDOWN_SECONDS;
    const t = setInterval(() => {
      left -= 1;
      setCountdown(left);
      if (left <= 0) {
        clearInterval(t);
        armedFor.current = armKey;
        start();
      }
    }, 1000);
    return () => {
      clearInterval(t);
      setState((s) => (s === "countdown" ? "idle" : s));
    };
  }, [handsFree, ready, disabled, armKey]); // eslint-disable-line react-hooks/exhaustive-deps

  async function start() {
    if (recorder.current?.state === "recording") return;
    armedFor.current = armKey;
    setError(null);
    setSilent(false);
    try {
      stream.current = await navigator.mediaDevices.getUserMedia({ audio: true });
    } catch {
      setState("idle");
      setError("Microphone permission was denied or no microphone was found. You can type your answer instead.");
      return;
    }
    onRecordingStart?.();
    const mime = MediaRecorder.isTypeSupported("audio/webm") ? "audio/webm" : "";
    const rec = new MediaRecorder(stream.current, mime ? { mimeType: mime } : undefined);
    chunks.current = [];
    discard.current = false;
    rec.ondataavailable = (e) => e.data.size && chunks.current.push(e.data);
    rec.onstop = finish;
    rec.start();
    recorder.current = rec;
    started.current = Date.now();
    setSeconds(0);
    setState("recording");
    onRecordingChange?.(true);

    // Level meter + silence detection (local only)
    const ctx = new AudioContext();
    audioCtx.current = ctx;
    ctx.resume().catch(() => undefined);
    const analyser = ctx.createAnalyser();
    ctx.createMediaStreamSource(stream.current).connect(analyser);
    const buf = new Uint8Array(analyser.fftSize);
    let lastSound = Date.now();
    let spoke = false;
    timer.current = setInterval(() => {
      analyser.getByteTimeDomainData(buf);
      let sum = 0;
      for (const v of buf) sum += (v - 128) ** 2;
      const rms = Math.sqrt(sum / buf.length) / 128;
      setLevel(Math.min(1, rms * 4));
      if (rms > 0.03) {
        lastSound = Date.now();
        spoke = true;
      }
      const quiet = (Date.now() - lastSound) / 1000;
      setSilent(!spoke && quiet > SILENCE_WARN_SECONDS);
      const elapsed = (Date.now() - started.current) / 1000;
      setSeconds(Math.floor(elapsed));
      if (elapsed >= limit.current || (auto.current && spoke && quiet >= SILENCE_STOP_SECONDS)) stop();
    }, 200);
  }

  function stop(cancel = false) {
    discard.current = cancel;
    if (timer.current) clearInterval(timer.current);
    timer.current = null;
    if (recorder.current?.state === "recording") recorder.current.stop();
  }

  async function finish() {
    const duration = (Date.now() - started.current) / 1000;
    cleanup();
    onRecordingChange?.(false);
    if (discard.current) {
      setState("idle");
      return;
    }
    setState("transcribing");
    const blob = new Blob(chunks.current, { type: recorder.current?.mimeType || "audio/webm" });
    chunks.current = []; // audio is discarded after upload
    const form = new FormData();
    form.append("file", blob, "answer.webm");
    try {
      const res = await api<{ text: string }>("/interviews/transcribe", { method: "POST", body: form });
      if (!res.text) setError("No speech was recognised. Tap the mic to try again, or type your answer.");
      else onTranscript(res.text, duration);
    } catch (e) {
      setError(errorMessage(e));
    } finally {
      setState("idle");
    }
  }

  const left = Math.max(0, maxSeconds - seconds);

  return (
    <div className="space-y-2">
      <div className="flex flex-wrap items-center gap-3">
        {state === "recording" ? (
          <>
            <Button type="button" variant="danger" onClick={() => stop()}>
              <Square className="h-4 w-4" aria-hidden /> Done, close mic
            </Button>
            <Button type="button" variant="ghost" onClick={() => stop(true)}>Discard</Button>
          </>
        ) : state === "countdown" ? (
          <>
            <Button type="button" onClick={start}>
              <Mic className="h-4 w-4" aria-hidden /> Answer now
            </Button>
            <span className="text-sm font-medium" role="status">Mic opens in {countdown}s...</span>
          </>
        ) : (
          <Button
            type="button"
            variant="secondary"
            onClick={start}
            disabled={disabled || state === "transcribing"}
            loading={state === "transcribing"}
          >
            <Mic className="h-4 w-4" aria-hidden /> {state === "transcribing" ? "Transcribing..." : "Tap to answer"}
          </Button>
        )}
        {state === "recording" && (
          <span className="flex items-center gap-2 text-sm" role="status">
            <span className="inline-block h-2.5 w-2.5 animate-pulse rounded-full bg-danger" aria-hidden />
            Mic on · {left}s left
            <span className="h-2 w-24 overflow-hidden rounded bg-surface-muted" aria-hidden>
              <span className="block h-full bg-primary" style={{ width: `${level * 100}%` }} />
            </span>
          </span>
        )}
        {state === "idle" && handsFree && !ready && !disabled && (
          <span className="flex items-center gap-1.5 text-xs text-muted">
            <MicOff className="h-3.5 w-3.5" aria-hidden /> Mic opens after the question is read
          </span>
        )}
      </div>
      {state === "recording" && (
        <div className="h-1 overflow-hidden rounded-full bg-surface-muted" aria-hidden>
          <div className="h-full bg-danger transition-[width] duration-200" style={{ width: `${(100 * seconds) / maxSeconds}%` }} />
        </div>
      )}
      {state === "recording" && silent && (
        <Alert tone="warning">No sound detected for {SILENCE_WARN_SECONDS} seconds. Check that your microphone is not muted.</Alert>
      )}
      {error && <Alert tone="warning">{error}</Alert>}
      <p className="text-xs text-muted">
        {handsFree
          ? `Hands-free: the mic closes when you stop speaking for ${SILENCE_STOP_SECONDS}s or when time runs out. `
          : "Tap to open the mic and tap again when you are done. "}
        Speech is transcribed after the mic closes; accents and speech differences are not penalised.
      </p>
    </div>
  );
}
