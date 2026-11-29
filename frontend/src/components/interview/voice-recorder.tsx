"use client";

import { Mic, Square } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { Alert, Button } from "@/components/ui";
import { api, errorMessage } from "@/lib/api";

const MAX_SECONDS = 180;
const SILENCE_SECONDS = 8;

/**
 * Records one answer with MediaRecorder, then sends it for BATCH transcription
 * (not streaming). The transcript is placed in the answer box so the candidate
 * can correct transcription mistakes before submitting.
 */
export function VoiceRecorder({
  onTranscript,
  onRecordingStart,
  onRecordingChange,
  disabled,
}: {
  onTranscript: (text: string, durationSeconds: number) => void;
  onRecordingStart?: () => void;
  onRecordingChange?: (recording: boolean) => void;
  disabled?: boolean;
}) {
  const [state, setState] = useState<"idle" | "recording" | "transcribing">("idle");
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

  function cleanup() {
    if (timer.current) clearInterval(timer.current);
    stream.current?.getTracks().forEach((t) => t.stop());
    stream.current = null;
    audioCtx.current?.close().catch(() => undefined);
    audioCtx.current = null;
  }
  useEffect(() => cleanup, []);

  async function start() {
    setError(null);
    setSilent(false);
    try {
      stream.current = await navigator.mediaDevices.getUserMedia({ audio: true });
    } catch {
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
    setState("recording");
    onRecordingChange?.(true);

    // Level meter + silence detection (local only)
    const ctx = new AudioContext();
    audioCtx.current = ctx;
    const analyser = ctx.createAnalyser();
    ctx.createMediaStreamSource(stream.current).connect(analyser);
    const buf = new Uint8Array(analyser.fftSize);
    let lastSound = Date.now();
    timer.current = setInterval(() => {
      analyser.getByteTimeDomainData(buf);
      let sum = 0;
      for (const v of buf) sum += (v - 128) ** 2;
      const rms = Math.sqrt(sum / buf.length) / 128;
      setLevel(Math.min(1, rms * 4));
      if (rms > 0.03) lastSound = Date.now();
      setSilent(Date.now() - lastSound > SILENCE_SECONDS * 1000);
      const elapsed = (Date.now() - started.current) / 1000;
      setSeconds(Math.floor(elapsed));
      if (elapsed >= MAX_SECONDS) stop();
    }, 200);
  }

  function stop(cancel = false) {
    discard.current = cancel;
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
      if (!res.text) setError("No speech was recognised. Try again or type your answer.");
      else onTranscript(res.text, duration);
    } catch (e) {
      setError(errorMessage(e));
    } finally {
      setState("idle");
    }
  }

  return (
    <div className="space-y-2">
      <div className="flex flex-wrap items-center gap-2">
        {state !== "recording" ? (
          <Button type="button" variant="secondary" onClick={start} disabled={disabled || state === "transcribing"} loading={state === "transcribing"}>
            <Mic className="h-4 w-4" aria-hidden /> {state === "transcribing" ? "Transcribing..." : "Record answer"}
          </Button>
        ) : (
          <>
            <Button type="button" variant="danger" onClick={() => stop()}>
              <Square className="h-4 w-4" aria-hidden /> Stop and transcribe
            </Button>
            <Button type="button" variant="ghost" onClick={() => stop(true)}>Discard</Button>
          </>
        )}
        {state === "recording" && (
          <span className="flex items-center gap-2 text-sm" role="status">
            <span className="inline-block h-2.5 w-2.5 rounded-full bg-danger" aria-hidden />
            Recording {seconds}s / {MAX_SECONDS}s
            <span className="h-2 w-24 overflow-hidden rounded bg-surface-muted" aria-hidden>
              <span className="block h-full bg-primary" style={{ width: `${level * 100}%` }} />
            </span>
          </span>
        )}
      </div>
      {state === "recording" && silent && (
        <Alert tone="warning">No sound detected for {SILENCE_SECONDS} seconds. Check that your microphone is not muted.</Alert>
      )}
      {error && <Alert tone="warning">{error}</Alert>}
      <p className="text-xs text-muted">
        Transcription is batch (after you stop), not live streaming. Edit the transcript if words were misheard; accents and speech differences are not penalised.
      </p>
    </div>
  );
}
