"use client";

import {
  AlertTriangle,
  ArrowLeft,
  Bot,
  Captions,
  CaptionsOff,
  ChevronDown,
  Eye,
  EyeOff,
  Loader2,
  PhoneOff,
  RotateCcw,
  Video,
  VideoOff,
  Volume2,
  VolumeX,
} from "lucide-react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useCallback, useEffect, useRef, useState } from "react";
import { CameraCheck, type CameraHandle, type FocusAlert } from "@/components/interview/camera-check";
import { Alert, Badge, Button, Card, LoadState, Textarea } from "@/components/ui";
import { VoiceRecorder } from "@/components/interview/voice-recorder";
import { api, ApiError, errorMessage } from "@/lib/api";
import { cn, formatDuration } from "@/lib/utils";

type Evaluation = {
  scores: Record<string, number | null>;
  overall: number;
  strengths: string[];
  improvements: string[];
  suggested_answer: string;
  evaluated_by: string;
  skipped?: boolean;
  /** Practice mode: set when the answer was wrong, "I don't know" or skipped. */
  struggled?: boolean;
  explanation?: string;
};
type Turn = {
  id: number;
  position: number;
  kind: "main" | "follow_up";
  question: string;
  topic: string | null;
  sources: {
    question_id?: number;
    interview_question_id?: number;
    origin?: "authentic" | "ai_generated";
    source_name?: string | null;
    source_url?: string | null;
    source_type?: string;
    generated?: boolean;
    by?: string;
    purpose?: string;
  }[];
  answer: string | null;
  generated_by: string;
  evaluation?: Evaluation;
};
type Session = {
  id: number;
  interview_type: string;
  mode: string;
  input_mode: string;
  difficulty: string;
  status: string;
  provider: string;
  max_questions: number;
  main_questions_asked: number;
  camera_consent: boolean;
  microphone_consent: boolean;
  turns: Turn[];
  disclaimer: string;
};

function speak(text: string, onSpeaking?: (speaking: boolean) => void) {
  if (typeof window === "undefined" || !("speechSynthesis" in window)) return;
  window.speechSynthesis.cancel();
  const u = new SpeechSynthesisUtterance(text);
  u.onstart = () => onSpeaking?.(true);
  u.onend = () => onSpeaking?.(false);
  u.onerror = () => onSpeaking?.(false);
  window.speechSynthesis.speak(u);
}

export function InterviewRoom({ id }: { id: number }) {
  const router = useRouter();
  const [session, setSession] = useState<Session | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [answer, setAnswer] = useState("");
  const [voiceDuration, setVoiceDuration] = useState<number | null>(null);
  const [busy, setBusy] = useState(false);
  const [readAloud, setReadAloud] = useState(false);
  const [strict, setStrict] = useState(true);
  // Focus warnings no longer pause while recording (they follow the interviewer mute button instead).
  const [, setRecording] = useState(false);
  const [focusAlert, setFocusAlert] = useState<FocusAlert>(null);
  const [confirmEnd, setConfirmEnd] = useState(false);
  const [disconnected, setDisconnected] = useState(false);
  const [speaking, setSpeaking] = useState(false);
  const [captions, setCaptions] = useState(true);
  const [camOn, setCamOn] = useState(false);
  const [elapsed, setElapsed] = useState(0);
  // Hands-free answering: mic opens by itself after each question and closes on silence / time limit.
  const [handsFree, setHandsFree] = useState(true);
  const [answerLimit, setAnswerLimit] = useState(120);
  const [sendIn, setSendIn] = useState<number | null>(null); // auto-send countdown after transcription
  const camera = useRef<CameraHandle>(null);

  // Call timer for the video-call layout
  useEffect(() => {
    const started = Date.now();
    const t = setInterval(() => setElapsed(Math.floor((Date.now() - started) / 1000)), 1000);
    return () => clearInterval(t);
  }, []);
  const answerBox = useRef<HTMLTextAreaElement>(null);
  const draftKey = `pf-interview-draft-${id}`;

  const load = useCallback(async () => {
    try {
      const s = await api<Session>(`/interviews/${id}`);
      setSession(s);
      setReadAloud((r) => r || s.input_mode === "voice" || s.input_mode === "video");
      setError(null);
      setDisconnected(false);
    } catch (e) {
      setError(errorMessage(e));
    }
  }, [id]);

  useEffect(() => {
    // eslint-disable-next-line react-hooks/set-state-in-effect -- initial load + restore draft
    load();
    try {
      setAnswer(sessionStorage.getItem(draftKey) ?? "");
    } catch {}
  }, [load, draftKey]);

  useEffect(() => {
    try {
      sessionStorage.setItem(draftKey, answer);
    } catch {}
  }, [answer, draftKey]);

  useEffect(() => {
    try {
      // eslint-disable-next-line react-hooks/set-state-in-effect -- restore saved preferences
      setHandsFree(localStorage.getItem("pf-handsfree") !== "0");
      setAnswerLimit(Number(localStorage.getItem("pf-answer-limit")) || 120);
    } catch {}
  }, []);

  const current = session?.turns.find((t) => t.answer === null);

  // The turn answered just before the current question: if the candidate struggled, the AI explains first.
  const justAnswered = session?.turns.filter((t) => t.answer !== null).at(-1);
  const teaching = justAnswered?.evaluation?.struggled && justAnswered.evaluation.explanation ? justAnswered : undefined;

  // Read each new question aloud (browser text-to-speech) and focus the answer box.
  // After a wrong / "I don't know" answer (practice mode) the AI first speaks the explanation.
  useEffect(() => {
    if (!current) return;
    if (readAloud) {
      const intro = teaching
        ? `Let me explain. ${teaching.evaluation!.explanation} ${isRelated(current) ? "Now, a related question." : "Let's move to the next question."} `
        : "";
      speak(intro + current.question, setSpeaking);
    }
    answerBox.current?.focus({ preventScroll: true });
    return () => {
      window.speechSynthesis?.cancel();
      setSpeaking(false);
    };
  }, [current?.id]); // eslint-disable-line react-hooks/exhaustive-deps

  async function saveCamera() {
    const summary = camera.current?.getSummary();
    if (session?.camera_consent && summary) {
      await api(`/interviews/${id}/camera-observations`, { method: "PUT", body: summary }).catch(() => undefined);
    }
  }

  async function finishAndGoToReport() {
    await saveCamera();
    camera.current?.stop();
    router.push(`/interviews/report?id=${id}`);
  }

  // Hands-free: after the transcript arrives, send it automatically unless the candidate chooses to edit.
  useEffect(() => {
    if (sendIn === null) return;
    if (sendIn <= 0) {
      // eslint-disable-next-line react-hooks/set-state-in-effect -- countdown finished
      setSendIn(null);
      submit();
      return;
    }
    const t = setTimeout(() => setSendIn((n) => (n === null ? null : n - 1)), 1000);
    return () => clearTimeout(t);
  }, [sendIn]); // eslint-disable-line react-hooks/exhaustive-deps

  async function submit(skipped = false) {
    setSendIn(null);
    if (busy || (!skipped && !answer.trim())) return;
    setBusy(true);
    setError(null);
    window.speechSynthesis?.cancel();
    try {
      const next = await api<Session>(`/interviews/${id}/answer`, {
        method: "POST",
        body: skipped
          ? { skipped: true }
          : { answer_text: answer, answer_source: voiceDuration != null ? "voice" : "text", audio_duration_seconds: voiceDuration },
      });
      setAnswer("");
      setVoiceDuration(null);
      setSession(next);
      if (next.status === "completed") await finishAndGoToReport();
    } catch (e) {
      // Keep the typed answer so nothing is lost on a network drop; offer retry.
      if (e instanceof ApiError && e.status === 0) setDisconnected(true);
      setError(errorMessage(e));
    } finally {
      setBusy(false);
    }
  }

  function toggleCamera() {
    if (camOn) camera.current?.stop();
    else camera.current?.start();
  }

  async function end() {
    setBusy(true);
    try {
      await api(`/interviews/${id}/end`, { method: "POST" });
      await finishAndGoToReport();
    } catch (e) {
      setError(errorMessage(e));
      setBusy(false);
    }
  }

  if (!session) return <LoadState loading={!error} error={error} onRetry={load} />;
  if (session.status === "completed") return <CompletedRedirect id={id} />;

  const answered = session.turns.filter((t) => t.answer !== null);
  const lastEvaluated = [...answered].reverse().find((t) => t.evaluation && !t.evaluation.skipped);
  const progress = Math.min(100, Math.round(((session.main_questions_asked - (current?.kind === "main" ? 1 : 0)) / session.max_questions) * 100));
  const words = answer.trim() ? answer.trim().split(/\s+/).length : 0;
  const isMock = session.provider.startsWith("mock");
  const typeLabel = session.interview_type === "hr" ? "HR" : session.interview_type;

  const focusBanner = (
    <div
      role="alert"
      aria-live="assertive"
      className={cn(
        "pointer-events-none fixed inset-x-0 top-3 z-50 flex justify-center px-4 transition-all duration-300",
        focusAlert ? "translate-y-0 opacity-100" : "-translate-y-4 opacity-0",
      )}
    >
      {focusAlert && (
        <div className="flex max-w-lg items-center gap-3 rounded-lg border border-amber-400/50 bg-amber-100 px-4 py-3 text-sm font-medium text-neutral-900 shadow-lg">
          <AlertTriangle className="h-5 w-5 shrink-0 text-amber-600" aria-hidden />
          <span>
            <span className="mr-1.5 text-xs font-semibold uppercase tracking-wide text-amber-700">AI Interviewer</span>
            {focusAlert.message}
          </span>
        </div>
      )}
    </div>
  );

  const answerForm = current && (
    <form
      onSubmit={(e) => {
        e.preventDefault();
        submit();
      }}
      className="space-y-3"
    >
      {(session.input_mode === "voice" || session.input_mode === "video") && session.microphone_consent && (
        <div className="space-y-3">
          <div className="flex flex-wrap items-center gap-x-4 gap-y-2 text-sm">
            <label className="flex items-center gap-2">
              <input
                type="checkbox"
                checked={handsFree}
                onChange={(e) => {
                  setHandsFree(e.target.checked);
                  try {
                    localStorage.setItem("pf-handsfree", e.target.checked ? "1" : "0");
                  } catch {}
                }}
              />
              Hands-free (mic opens after each question)
            </label>
            <label className="flex items-center gap-2">
              Answer time
              <select
                className="rounded-md border border-border bg-surface px-2 py-1 text-sm"
                value={answerLimit}
                onChange={(e) => {
                  setAnswerLimit(Number(e.target.value));
                  try {
                    localStorage.setItem("pf-answer-limit", e.target.value);
                  } catch {}
                }}
              >
                {[30, 60, 90, 120, 180].map((n) => (
                  <option key={n} value={n}>{n < 60 ? `${n}s` : `${n / 60} min`}</option>
                ))}
              </select>
            </label>
          </div>
          <VoiceRecorder
            disabled={busy}
            handsFree={handsFree}
            ready={!speaking && !busy && sendIn === null}
            armKey={current.id}
            maxSeconds={answerLimit}
            onRecordingStart={() => window.speechSynthesis?.cancel()}
            onRecordingChange={setRecording}
            onTranscript={(text, duration) => {
              setAnswer((a) => (a ? `${a} ${text}` : text));
              setVoiceDuration(duration);
              if (handsFree) setSendIn(5);
            }}
          />
          {sendIn !== null && (
            <div className="flex flex-wrap items-center gap-2 rounded-lg bg-primary-soft px-3 py-2 text-sm" role="status">
              Sending your answer in {sendIn}s...
              <Button type="button" size="sm" onClick={() => submit()}>Send now</Button>
              <Button type="button" size="sm" variant="ghost" onClick={() => { setSendIn(null); answerBox.current?.focus(); }}>
                Edit first
              </Button>
            </div>
          )}
        </div>
      )}
      <label htmlFor="answer" className="sr-only">Your answer</label>
      <Textarea
        id="answer"
        ref={answerBox}
        value={answer}
        maxLength={8000}
        disabled={busy}
        onChange={(e) => {
          setSendIn(null);
          setAnswer(e.target.value);
        }}
        onKeyDown={(e) => {
          if (e.key === "Enter" && (e.ctrlKey || e.metaKey)) {
            e.preventDefault();
            submit();
          }
        }}
        placeholder={
          session.input_mode === "text"
            ? "Type your answer. Structure it: direct answer, reasoning, then an example."
            : "Speak when the mic opens, or type here. The transcript appears here before it is sent."
        }
        className="min-h-32 resize-y text-base leading-relaxed"
      />
      <div className="flex flex-wrap items-center gap-2">
        <Button type="submit" loading={busy} disabled={!answer.trim()}>Submit answer</Button>
        <Button type="button" variant="ghost" onClick={() => submit(true)} disabled={busy}>Skip</Button>
        <span className="ml-auto text-xs text-muted">{words} words · Ctrl+Enter to send</span>
      </div>
      {busy && (
        <p className="flex items-center gap-2 text-sm text-muted" role="status">
          <Loader2 className="h-4 w-4 animate-spin" aria-hidden /> Reviewing your answer and preparing the next question...
        </p>
      )}
    </form>
  );

  const errorBox = error && (
    <Alert tone="danger" title={disconnected ? "Connection lost" : undefined}>
      {error}
      {disconnected && (
        <Button size="sm" variant="secondary" className="mt-2" onClick={() => submit()}>
          Retry sending (your answer was kept)
        </Button>
      )}
    </Alert>
  );

  // ---------------- Video-call layout ----------------
  if (session.input_mode === "video") {
    return (
      <div className="-mx-4 -my-6 sm:-mx-8">
        {focusBanner}
        <section aria-label="Video call" className="bg-neutral-950 px-4 pb-5 pt-4 text-white sm:px-8">
          <div className="mx-auto max-w-6xl">
            <div className="mb-3 flex flex-wrap items-center gap-3 text-sm">
              <Link href="/interviews" className="rounded p-1 text-neutral-400 hover:text-white" aria-label="Back to interviews">
                <ArrowLeft className="h-5 w-5" />
              </Link>
              <span className="flex items-center gap-1.5 rounded-full bg-red-600/90 px-2 py-0.5 text-xs font-semibold">
                <span className="h-1.5 w-1.5 rounded-full bg-white" aria-hidden /> LIVE
              </span>
              <h1 className="font-semibold capitalize">{typeLabel} interview · video call</h1>
              <span className="font-mono tabular-nums text-neutral-400" aria-label="Call duration">{formatDuration(elapsed)}</span>
              <span className="ml-auto text-neutral-400">
                Question {Math.max(1, session.main_questions_asked)} of {session.max_questions}
                {isMock && " · Demo AI"}
              </span>
            </div>

            <div className="grid gap-3 md:grid-cols-2">
              {/* Interviewer tile */}
              <div className="relative flex aspect-video items-center justify-center overflow-hidden rounded-xl bg-gradient-to-b from-slate-800 to-neutral-900">
                <div
                  className={cn(
                    "flex h-24 w-24 items-center justify-center rounded-full bg-slate-600/40 text-slate-200 ring-4 transition-all duration-300 sm:h-28 sm:w-28",
                    speaking ? "scale-105 ring-slate-300/70" : "ring-transparent",
                  )}
                >
                  <Bot className="h-12 w-12" aria-hidden />
                </div>
                <span className="absolute bottom-2 left-2 rounded bg-black/60 px-2 py-0.5 text-xs">AI Interviewer</span>
                {speaking && (
                  <span className="absolute right-2 top-2 flex items-center gap-1 rounded-full bg-black/60 px-2 py-0.5 text-[11px]" role="status">
                    <Volume2 className="h-3 w-3" aria-hidden /> Speaking
                  </span>
                )}
                {busy && (
                  <span className="absolute right-2 top-2 flex items-center gap-1 rounded-full bg-black/60 px-2 py-0.5 text-[11px]" role="status">
                    <Loader2 className="h-3 w-3 animate-spin" aria-hidden /> Thinking
                  </span>
                )}
              </div>
              {/* Candidate tile */}
              <div className={cn("relative aspect-video overflow-hidden rounded-xl ring-2", focusAlert ? "ring-amber-400" : "ring-transparent")}>
                <CameraCheck
                  ref={camera}
                  variant="tile"
                  label="You"
                  autoStart
                  strict={strict}
                  muteVoice={!readAloud}
                  onAlert={setFocusAlert}
                  onActiveChange={setCamOn}
                />
              </div>
            </div>

            {teaching && current && (
              <div className="mx-auto mt-4 max-w-3xl">
                <ExplanationCard turn={teaching} next={current} dark />
              </div>
            )}
            {captions && current && (
              <p className="mx-auto mt-4 max-w-3xl rounded-lg bg-black/70 px-4 py-3 text-center text-base leading-relaxed sm:text-lg" aria-live="polite">
                <span className="mr-2 text-xs font-semibold uppercase tracking-wide text-slate-300">
                  {questionLabel(current)}
                </span>
                {current.question}
              </p>
            )}

            <div className="mt-4 flex items-center justify-center gap-2 sm:gap-3" role="toolbar" aria-label="Call controls">
              <CallButton label={camOn ? "Turn camera off" : "Turn camera on"} icon={camOn ? Video : VideoOff} active={camOn} onClick={toggleCamera} />
              <CallButton label={captions ? "Hide captions" : "Show captions"} icon={captions ? Captions : CaptionsOff} active={captions} onClick={() => setCaptions(!captions)} />
              <CallButton label="Repeat the question" icon={RotateCcw} active onClick={() => current && speak(current.question, setSpeaking)} />
              <CallButton label={readAloud ? "Mute interviewer voice" : "Unmute interviewer voice"} icon={readAloud ? Volume2 : VolumeX} active={readAloud} onClick={() => setReadAloud(!readAloud)} />
              <CallButton label={strict ? "Turn focus reminders off" : "Turn focus reminders on"} icon={strict ? Eye : EyeOff} active={strict} onClick={() => setStrict(!strict)} />
              <button
                type="button"
                onClick={() => (confirmEnd ? end() : setConfirmEnd(true))}
                disabled={busy}
                aria-label={confirmEnd ? "Confirm end call" : "End call"}
                className="flex h-11 items-center gap-2 rounded-full bg-red-600 px-4 text-sm font-semibold hover:bg-red-500 disabled:opacity-50"
              >
                <PhoneOff className="h-5 w-5" aria-hidden /> {confirmEnd ? "Confirm end" : "End"}
              </button>
              {confirmEnd && (
                <button type="button" onClick={() => setConfirmEnd(false)} className="text-sm text-neutral-400 underline">
                  Cancel
                </button>
              )}
            </div>
          </div>
        </section>

        <div className="mx-auto max-w-4xl space-y-5 px-4 py-6 sm:px-8">
          {current && (
            <section aria-label="Your answer" className="rounded-xl border border-border bg-surface p-5">
              <h2 className="mb-3 text-sm font-semibold">Your answer</h2>
              {answerForm}
            </section>
          )}
          {errorBox}
          {lastEvaluated?.evaluation && <EvaluationCard turn={lastEvaluated} title="Feedback on your last answer" />}
          {session.mode === "realistic" && answered.length > 0 && (
            <p className="text-sm text-muted">Realistic mode: feedback is shown in the report at the end.</p>
          )}
          <p className="text-xs leading-relaxed text-muted">
            {session.disclaimer} Your camera is analysed only on this device for focus reminders and never affects any score.
            Speech is transcribed after you stop recording (not live streaming).
          </p>
        </div>
      </div>
    );
  }

  return (
    <div className="-mx-4 -my-6 sm:-mx-8">
      {focusBanner}

      {/* Sticky header with progress */}
      <header className="sticky top-0 z-30 border-b border-border bg-surface/95 px-4 py-3 backdrop-blur sm:px-8">
        <div className="mx-auto flex max-w-6xl flex-wrap items-center gap-3">
          <Link href="/interviews" className="rounded-md p-1 text-muted hover:text-foreground" aria-label="Back to interviews">
            <ArrowLeft className="h-5 w-5" />
          </Link>
          <div className="min-w-0 flex-1">
            <div className="flex flex-wrap items-center gap-2">
              <h1 className="text-base font-semibold capitalize">{typeLabel} interview</h1>
              <Badge tone="primary" className="capitalize">{session.mode}</Badge>
              <Badge className="capitalize">{session.difficulty}</Badge>
              {isMock && <Badge tone="warning">Demo AI</Badge>}
            </div>
            <div className="mt-2 flex items-center gap-3">
              <div
                className="h-1.5 flex-1 overflow-hidden rounded-full bg-surface-muted"
                role="progressbar"
                aria-valuenow={progress}
                aria-valuemin={0}
                aria-valuemax={100}
                aria-label="Interview progress"
              >
                <div className="h-full rounded-full bg-primary transition-[width] duration-500" style={{ width: `${progress}%` }} />
              </div>
              <span className="shrink-0 text-xs text-muted">
                Question {Math.max(1, session.main_questions_asked)} of {session.max_questions}
              </span>
            </div>
          </div>
          {confirmEnd ? (
            <div className="flex items-center gap-2">
              <span className="text-sm text-muted">End now?</span>
              <Button size="sm" variant="danger" loading={busy} onClick={end}>End interview</Button>
              <Button size="sm" variant="secondary" onClick={() => setConfirmEnd(false)}>Cancel</Button>
            </div>
          ) : (
            <Button size="sm" variant="secondary" onClick={() => setConfirmEnd(true)} disabled={busy}>End interview</Button>
          )}
        </div>
      </header>

      <div className="mx-auto grid max-w-6xl gap-6 px-4 py-6 sm:px-8 lg:grid-cols-[minmax(0,1fr)_20rem]">
        <div className="space-y-5">
          {teaching && current && <ExplanationCard turn={teaching} next={current} />}

          {/* Current question */}
          {current && (
            <section aria-labelledby="current-q" className="rounded-xl border border-border bg-surface p-5 sm:p-6">
              <div className="flex items-start gap-4">
                <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-full bg-primary-soft text-primary" aria-hidden>
                  <Bot className="h-5 w-5" />
                </div>
                <div className="min-w-0 flex-1">
                  <div className="flex flex-wrap items-center gap-2 text-xs text-muted">
                    <span className="font-medium text-foreground">Interviewer</span>
                    <span>·</span>
                    <span>{isRelated(current) ? "Related question" : current.kind === "follow_up" ? "Follow-up question" : "New question"}</span>
                    {current.topic && <Badge>{current.topic}</Badge>}
                  </div>
                  <p id="current-q" className="mt-2 text-lg font-medium leading-relaxed sm:text-xl">{current.question}</p>
                  <div className="mt-3 flex flex-wrap items-center gap-3 text-xs text-muted">
                    <button type="button" onClick={() => speak(current.question, setSpeaking)} className="inline-flex items-center gap-1 rounded hover:text-foreground">
                      <Volume2 className="h-3.5 w-3.5" aria-hidden /> Replay question
                    </button>
                    {current.sources[0]?.origin === "authentic" && (
                      <span>
                        Authentic interview question
                        {current.sources[0].source_url && (
                          <>
                            {" · "}
                            <a href={current.sources[0].source_url} target="_blank" rel="noreferrer" className="underline hover:text-foreground">
                              {current.sources[0].source_name ?? "source"}
                            </a>
                          </>
                        )}
                      </span>
                    )}
                    {current.sources[0]?.origin === "ai_generated" && <span>AI-generated interview question</span>}
                    {!current.sources[0]?.origin && current.sources[0]?.source_type && <span>Source: question bank ({current.sources[0].source_type.replace("_", " ")})</span>}
                    {current.sources[0]?.generated && <span>Source: generated follow-up</span>}
                  </div>
                </div>
              </div>
            </section>
          )}

          {/* Answer composer */}
          {current && (
            <section aria-label="Your answer" className="rounded-xl border border-border bg-surface p-5 sm:p-6">
              {answerForm}
            </section>
          )}

          {errorBox}

          {/* Latest feedback (practice mode) */}
          {lastEvaluated?.evaluation && (
            <section aria-label="Feedback on your last answer">
              <EvaluationCard turn={lastEvaluated} title="Feedback on your last answer" open />
            </section>
          )}
          {session.mode === "realistic" && answered.length > 0 && (
            <p className="text-sm text-muted">Realistic mode: feedback is shown in the report at the end.</p>
          )}

          {/* History */}
          {answered.length > 0 && (
            <details className="group rounded-xl border border-border bg-surface">
              <summary className="flex cursor-pointer list-none items-center justify-between px-5 py-4 text-sm font-medium">
                Conversation so far ({answered.length} answered)
                <ChevronDown className="h-4 w-4 transition-transform group-open:rotate-180" aria-hidden />
              </summary>
              <ol className="space-y-4 border-t border-border px-5 py-4">
                {answered.map((t) => (
                  <li key={t.id} className="space-y-2 text-sm">
                    <p className="font-medium">
                      <span className="text-muted">{t.kind === "follow_up" ? "Follow-up" : `Q${t.position + 1}`}: </span>
                      {t.question}
                    </p>
                    <p className="whitespace-pre-wrap rounded-lg bg-surface-muted p-3">{t.answer || <em>Skipped</em>}</p>
                    {t.evaluation && !t.evaluation.skipped && t.id !== lastEvaluated?.id && <EvaluationCard turn={t} />}
                  </li>
                ))}
              </ol>
            </details>
          )}
        </div>

        {/* Side panel */}
        <aside className="space-y-4 lg:sticky lg:top-24 lg:self-start">
          <Card className="p-4">
            <h2 className="mb-3 text-sm font-semibold">Camera</h2>
            {session.camera_consent ? (
              <>
                <CameraCheck ref={camera} autoStart strict={strict} muteVoice={!readAloud} onAlert={setFocusAlert} />
                <label className="mt-3 flex items-start gap-2 text-sm">
                  <input type="checkbox" className="mt-1" checked={strict} onChange={(e) => setStrict(e.target.checked)} />
                  <span>
                    Focus reminders
                    <span className="block text-xs text-muted">Spoken and on-screen reminders if you look away, leave the frame or someone else appears.</span>
                  </span>
                </label>
              </>
            ) : (
              <p className="text-sm text-muted">Camera is off for this interview. Enable camera consent when starting an interview to use focus reminders.</p>
            )}
          </Card>
          <Card className="p-4">
            <h2 className="mb-2 text-sm font-semibold">Audio</h2>
            <Button variant="ghost" size="sm" className="-ml-2" onClick={() => setReadAloud(!readAloud)} aria-pressed={readAloud}>
              {readAloud ? <Volume2 className="h-4 w-4" aria-hidden /> : <VolumeX className="h-4 w-4" aria-hidden />}
              {readAloud ? "Questions read aloud" : "Read questions aloud"}
            </Button>
            <p className="mt-1 text-xs text-muted">Uses your browser&apos;s built-in text-to-speech.</p>
          </Card>
          <p className="px-1 text-xs leading-relaxed text-muted">
            {session.disclaimer} Camera observations are processed on this device and never affect any score.
          </p>
        </aside>
      </div>
    </div>
  );
}

const isRelated = (t: Turn) => t.sources.some((s) => s.purpose === "check_understanding");
const questionLabel = (t: Turn) => (isRelated(t) ? "Related question" : t.kind === "follow_up" ? "Follow-up" : "Interviewer");

// Practice mode: shown after a wrong / "I don't know" / skipped answer, before the next question.
function ExplanationCard({ turn, next, dark = false }: { turn: Turn; next?: Turn; dark?: boolean }) {
  return (
    <section
      aria-label="Explanation"
      className={cn(
        "rounded-xl border p-4 text-sm leading-relaxed sm:p-5",
        dark ? "border-sky-400/40 bg-sky-950/60 text-sky-50" : "border-primary/30 bg-primary-soft text-foreground",
      )}
    >
      <p className={cn("mb-1 flex items-center gap-2 text-xs font-semibold uppercase tracking-wide", dark ? "text-sky-200" : "text-primary")}>
        <Bot className="h-4 w-4" aria-hidden /> Let me explain
      </p>
      <p>{turn.evaluation!.explanation}</p>
      <p className={cn("mt-2 text-xs", dark ? "text-sky-200/80" : "text-muted")}>
        {next
          ? isRelated(next)
            ? "Now a related question to check your understanding."
            : "Moving on to the next question."
          : "That was the last question."}
      </p>
    </section>
  );
}

function CallButton({
  label,
  icon: Icon,
  active,
  onClick,
}: {
  label: string;
  icon: React.ComponentType<{ className?: string; "aria-hidden"?: boolean }>;
  active: boolean;
  onClick: () => void;
}) {
  return (
    <button
      type="button"
      onClick={onClick}
      aria-label={label}
      title={label}
      aria-pressed={active}
      className={cn(
        "flex h-11 w-11 items-center justify-center rounded-full transition-colors",
        active ? "bg-neutral-800 hover:bg-neutral-700" : "bg-neutral-200 text-neutral-900 hover:bg-white",
      )}
    >
      <Icon className="h-5 w-5" aria-hidden />
    </button>
  );
}

function CompletedRedirect({ id }: { id: number }) {
  const router = useRouter();
  useEffect(() => router.replace(`/interviews/report?id=${id}`), [id, router]);
  return <LoadState loading error={null} />;
}

function EvaluationCard({ turn, title, open = false }: { turn: Turn; title?: string; open?: boolean }) {
  const ev = turn.evaluation!;
  const tone = ev.overall >= 3.5 ? "text-success" : ev.overall >= 2.5 ? "text-warning" : "text-danger";
  return (
    <details className="group rounded-xl border border-border bg-surface" open={open}>
      <summary className="flex cursor-pointer list-none items-center justify-between gap-3 px-5 py-4">
        <span className="text-sm font-medium">{title ?? "Feedback"}</span>
        <span className="flex items-center gap-2">
          <span className={cn("text-lg font-semibold tabular-nums", tone)}>{ev.overall}</span>
          <span className="text-xs text-muted">/ 5</span>
          <ChevronDown className="h-4 w-4 transition-transform group-open:rotate-180" aria-hidden />
        </span>
      </summary>
      <div className="space-y-3 border-t border-border px-5 py-4 text-sm">
        <dl className="grid grid-cols-2 gap-2 sm:grid-cols-3">
          {Object.entries(ev.scores).map(([k, v]) => (
            <div key={k} className="rounded-lg bg-surface-muted px-3 py-2">
              <dt className="text-xs capitalize text-muted">{k}</dt>
              <dd className="font-medium">{v ?? "n/a"}</dd>
            </div>
          ))}
        </dl>
        {ev.strengths.length > 0 && <p><strong>What worked:</strong> {ev.strengths.join(" ")}</p>}
        {ev.improvements.length > 0 && <p><strong>To improve:</strong> {ev.improvements.join(" ")}</p>}
        {ev.explanation && <p><strong>Explanation:</strong> {ev.explanation}</p>}
        {ev.suggested_answer && <p className="text-muted">{ev.suggested_answer}</p>}
        <p className="text-xs text-muted">Practice feedback by {ev.evaluated_by}.</p>
      </div>
    </details>
  );
}
