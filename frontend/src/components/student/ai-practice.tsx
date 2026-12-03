"use client";

import { ArrowUp, Bookmark, BookmarkCheck, CheckCircle2, Lightbulb, RefreshCw, SkipForward, Sparkles, Target, XCircle, Zap } from "lucide-react";
import { useSearchParams } from "next/navigation";
import { useEffect, useMemo, useRef, useState } from "react";
import { BrandIcon } from "@/components/brand/brand-logo";
import { Avatar, Badge, Button, Card, Field, Input, ProgressRing, SegmentedControl, Select, useToast } from "@/components/ui";
import { CHAPTERS, type Difficulty } from "@/lib/mock/catalog";
import { answerLabel, isCorrect, type Question, QUESTIONS } from "@/lib/mock/questions";
import { MASTERY } from "@/lib/mock/student";
import { useStudentStore } from "@/lib/mock/student-store";
import { useSession } from "@/lib/session";
import { cn } from "@/lib/utils";

type Level = Difficulty | "Adaptive";
type Msg =
  | { id: number; role: "tutor"; kind: "text"; text: string; tag?: string }
  | { id: number; role: "tutor"; kind: "question"; q: Question; index: number }
  | { id: number; role: "tutor"; kind: "feedback"; q: Question; correct: boolean; response: string; timeSec: number }
  | { id: number; role: "user"; text: string };

type NewMsg = Msg extends infer M ? (M extends Msg ? Omit<M, "id"> : never) : never;

const SUBJECTS = ["Physics", "Chemistry", "Mathematics", "Biology"];

function hintsFor(q: Question) {
  const firstSentence = q.explanation.split(/(?<=\.)\s/)[0];
  const approach = firstSentence.split(/[=:]/)[0].trim();
  return [
    `Concept: this is a ${q.topic.toLowerCase()} question. Which definition, law or property connects the quantities you're given to what's asked?`,
    `Approach: start from ${approach.length > 12 && approach.length < 140 ? `“${approach}”` : `the standard ${q.topic.toLowerCase()} relation`} and substitute carefully.`,
    `First step: ${firstSentence}`,
  ];
}

const CANNED: [RegExp, string][] = [
  [/catalyst/i, "A catalyst lowers the activation energy of both the forward and backward reactions by the same amount, so both rates rise equally. Equilibrium is reached faster, but the position of equilibrium — and K — stays the same. K depends only on temperature."],
  [/king|property|definite/i, "King's property: ∫₀^a f(x) dx = ∫₀^a f(a − x) dx. It shines when f(x) + f(a − x) simplifies — e.g. sin²x + cos²x = 1 on [0, π/2]. Write I both ways, add them, and solve for I."],
  [/friction/i, "Static friction is self-adjusting: it equals whatever is needed to prevent slipping, up to the limit μₛN. Only when the applied force exceeds μₛN does the block slide, and then kinetic friction μₖN acts."],
  [/rolling|roll/i, "For rolling without slipping, v = ωR. Total KE = ½Mv² + ½Iω². For a solid cylinder (I = ½MR²) that's ¾Mv², so one third of the KE is rotational."],
  [/bayes|conditional/i, "P(A|B) = P(A ∩ B) / P(B). Bayes' theorem flips it: P(A|B) = P(B|A)·P(A) / P(B), where P(B) comes from the total probability over all cases."],
];

export function AiPractice() {
  const params = useSearchParams();
  const { user } = useSession();
  const store = useStudentStore();
  const toast = useToast();
  const initialChapter = CHAPTERS.find((c) => c.name === params.get("topic"));
  const [subject, setSubject] = useState(initialChapter?.subject ?? "Mathematics");
  const [chapter, setChapter] = useState(initialChapter?.name ?? "Definite Integration");
  const [level, setLevel] = useState<Level>((params.get("difficulty") as Level) ?? "Adaptive");
  const [messages, setMessages] = useState<Msg[]>([]);
  const [typing, setTyping] = useState(false);
  const [current, setCurrent] = useState<{ q: Question; started: number; hintsUsed: number; answered: boolean } | null>(null);
  const [selected, setSelected] = useState<number[]>([]);
  const [numeric, setNumeric] = useState("");
  const [input, setInput] = useState("");
  const [stats, setStats] = useState({ answered: 0, correct: 0, streak: 0, hints: 0 });
  const nextId = useRef(1);
  const scroller = useRef<HTMLDivElement>(null);
  const asked = useRef<Set<string>>(new Set());

  const pool = useMemo(() => {
    const objective = QUESTIONS.filter((q) => q.type !== "Descriptive");
    const inChapter = objective.filter((q) => q.chapter === chapter);
    const base = inChapter.length ? inChapter : objective.filter((q) => q.subject === subject);
    return base.length ? base : objective;
  }, [chapter, subject]);

  const mastery = MASTERY.find((m) => m.chapter === chapter);
  const sessionMastery = Math.min(99, (mastery?.mastery ?? 50) + stats.correct * 2 - (stats.answered - stats.correct));

  function push(m: NewMsg | NewMsg[]) {
    const arr = Array.isArray(m) ? m : [m];
    setMessages((all) => [...all, ...arr.map((x) => ({ ...x, id: nextId.current++ }) as Msg)]);
  }

  function tutorSays(m: NewMsg | NewMsg[], delay = 700) {
    setTyping(true);
    window.setTimeout(() => {
      setTyping(false);
      push(m);
    }, delay);
  }

  function pickQuestion(): Question {
    const target: Difficulty = level === "Adaptive" ? (stats.streak >= 2 ? "Hard" : stats.answered && stats.correct / stats.answered < 0.5 ? "Easy" : "Medium") : level;
    const fresh = pool.filter((q) => !asked.current.has(q.id));
    const candidates = fresh.length ? fresh : pool;
    if (!fresh.length) asked.current.clear();
    const byLevel = candidates.filter((q) => q.difficulty === target);
    const list = byLevel.length ? byLevel : candidates;
    return list[(stats.answered * 7 + list.length) % list.length];
  }

  function newQuestion() {
    const q = pickQuestion();
    asked.current.add(q.id);
    setSelected([]);
    setNumeric("");
    setCurrent({ q, started: Date.now(), hintsUsed: 0, answered: false });
    tutorSays({ role: "tutor", kind: "question", q, index: stats.answered + 1 }, 900);
  }

  // Start / restart the session when the topic changes.
  useEffect(() => {
    asked.current.clear();
    // eslint-disable-next-line react-hooks/set-state-in-effect -- reset the conversation for a new topic
    setMessages([]);
    setCurrent(null);
    setStats({ answered: 0, correct: 0, streak: 0, hints: 0 });
    const first = user?.name.split(" ")[0] ?? "there";
    push({
      role: "tutor",
      kind: "text",
      text: `Hi ${first}! Let's work on ${chapter}. Your current mastery is ${mastery?.mastery ?? "—"}%. I'll ask exam-style questions at ${level === "Adaptive" ? "a difficulty that adapts to you" : `${level.toLowerCase()} difficulty`}. Ask for a hint any time — try not to peek at the answer first.`,
    });
    const t = window.setTimeout(() => newQuestion(), 50);
    return () => window.clearTimeout(t);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [chapter]);

  useEffect(() => {
    scroller.current?.scrollTo({ top: scroller.current.scrollHeight, behavior: "smooth" });
  }, [messages, typing]);

  function submit() {
    if (!current || current.answered) return;
    const q = current.q;
    const response: number | number[] | string = q.type === "MCQ" ? selected[0] : q.type === "Multi-select" ? selected : numeric;
    const ok = isCorrect(q, response);
    if (ok === null) {
      toast({ tone: "warning", title: "Choose or enter an answer first" });
      return;
    }
    const timeSec = Math.round((Date.now() - current.started) / 1000);
    const label = q.type === "Numeric" ? numeric : q.type === "MCQ" ? (q.options?.[selected[0]] ?? "") : selected.map((i) => q.options?.[i]).join("; ");
    setCurrent({ ...current, answered: true });
    push({ role: "user", text: label });
    setStats((s) => ({ ...s, answered: s.answered + 1, correct: s.correct + (ok ? 1 : 0), streak: ok ? s.streak + 1 : 0 }));
    tutorSays({ role: "tutor", kind: "feedback", q, correct: ok, response: label, timeSec }, 800);
  }

  function hint() {
    if (!current || current.answered) return;
    const n = current.hintsUsed;
    if (n >= 3) {
      toast({ tone: "info", title: "All three hints used", description: "Try answering, or ask for the full explanation." });
      return;
    }
    push({ role: "user", text: n === 0 ? "Can I get a hint?" : "Another hint, please." });
    setCurrent({ ...current, hintsUsed: n + 1 });
    setStats((s) => ({ ...s, hints: s.hints + 1 }));
    tutorSays({ role: "tutor", kind: "text", text: hintsFor(current.q)[n], tag: `Hint ${n + 1} of 3 · ${["Concept", "Approach", "First step"][n]}` }, 650);
  }

  function reveal() {
    if (!current || current.answered) return;
    setCurrent({ ...current, answered: true });
    push({ role: "user", text: "Show me the solution." });
    setStats((s) => ({ ...s, answered: s.answered + 1, streak: 0 }));
    tutorSays({ role: "tutor", kind: "feedback", q: current.q, correct: false, response: "(skipped)", timeSec: Math.round((Date.now() - current.started) / 1000) }, 700);
  }

  function ask(e: React.FormEvent) {
    e.preventDefault();
    const text = input.trim();
    if (!text) return;
    setInput("");
    push({ role: "user", text });
    if (/next|another|new question/i.test(text)) {
      newQuestion();
      return;
    }
    if (/hint/i.test(text) && current && !current.answered) {
      hint();
      return;
    }
    const canned = CANNED.find(([re]) => re.test(text));
    const reply = canned
      ? canned[1]
      : current
        ? `Good question. For this ${current.q.topic.toLowerCase()} problem, the key idea is: ${current.q.explanation.split(/(?<=\.)\s/)[0]} If something specific is unclear, tell me which step and I'll break it down further.`
        : `Here's how I'd approach ${chapter}: revise the core formulas, then practise 10–15 mixed questions, reviewing every mistake. Want me to start with a medium-difficulty question?`;
    tutorSays({ role: "tutor", kind: "text", text: reply }, 1100);
  }

  const chapters = CHAPTERS.filter((c) => c.subject === subject);
  const accuracy = stats.answered ? Math.round((stats.correct / stats.answered) * 100) : 0;

  return (
    <div className="grid gap-5 xl:grid-cols-[1fr_320px]">
      <Card className="flex h-[calc(100vh-9rem)] min-h-[560px] flex-col p-0">
        {/* Header with selectors */}
        <div className="flex flex-col gap-3 border-b border-border p-4 lg:flex-row lg:items-end">
          <div className="flex items-center gap-3 lg:mr-auto">
            <BrandIcon className="h-9 w-9 rounded-xl" />
            <div>
              <h1 className="text-base font-semibold">AI Practice Tutor</h1>
              <p className="text-xs text-muted">Exam-style questions, hints and step-by-step feedback</p>
            </div>
          </div>
          <div className="grid grid-cols-2 gap-2 sm:flex sm:items-end">
            <Field label="Subject" htmlFor="pr-subject">
              <Select
                id="pr-subject"
                value={subject}
                onChange={(e) => {
                  setSubject(e.target.value);
                  const c = CHAPTERS.find((x) => x.subject === e.target.value);
                  if (c) setChapter(c.name);
                }}
                className="h-9 sm:w-36"
              >
                {SUBJECTS.map((s) => (
                  <option key={s}>{s}</option>
                ))}
              </Select>
            </Field>
            <Field label="Chapter" htmlFor="pr-chapter">
              <Select id="pr-chapter" value={chapter} onChange={(e) => setChapter(e.target.value)} className="h-9 sm:w-52">
                {chapters.map((c) => (
                  <option key={c.id}>{c.name}</option>
                ))}
              </Select>
            </Field>
            <div className="col-span-2">
              <p className="mb-1.5 text-sm font-medium">Difficulty</p>
              <SegmentedControl
                label="Difficulty"
                size="sm"
                value={level}
                onChange={(v) => {
                  setLevel(v);
                  toast({ tone: "info", title: `Difficulty set to ${v}`, description: "Applies from the next question." });
                }}
                options={(["Adaptive", "Easy", "Medium", "Hard"] as Level[]).map((l) => ({ value: l, label: l }))}
              />
            </div>
          </div>
        </div>

        {/* Messages */}
        <div ref={scroller} className="scroll-thin min-h-0 flex-1 space-y-5 overflow-y-auto bg-surface-muted/30 p-4 sm:p-6" aria-live="polite">
          {messages.map((m) => {
            if (m.role === "user")
              return (
                <div key={m.id} className="fade-in flex justify-end gap-2.5">
                  <div className="max-w-[80%] rounded-2xl rounded-tr-sm bg-primary px-4 py-2.5 text-sm text-white">{m.text}</div>
                  <Avatar name={user?.name ?? "You"} className="hidden sm:inline-grid" />
                </div>
              );
            return (
              <div key={m.id} className="fade-in flex gap-2.5">
                <BrandIcon className="h-8 w-8 shrink-0 rounded-lg" />
                <div className="min-w-0 max-w-[92%] flex-1 sm:max-w-[85%]">
                  {m.kind === "text" && (
                    <div className="rounded-2xl rounded-tl-sm border border-border bg-surface px-4 py-3 text-sm leading-relaxed">
                      {m.tag && (
                        <p className="mb-1 flex items-center gap-1.5 text-[11px] font-semibold uppercase tracking-wider text-primary">
                          <Lightbulb className="h-3.5 w-3.5" /> {m.tag}
                        </p>
                      )}
                      {m.text}
                    </div>
                  )}
                  {m.kind === "question" && <QuestionBubble m={m} current={current} selected={selected} setSelected={setSelected} numeric={numeric} setNumeric={setNumeric} onSubmit={submit} />}
                  {m.kind === "feedback" && (
                    <div className={cn("rounded-2xl rounded-tl-sm border px-4 py-3 text-sm", m.correct ? "border-success/30 bg-success-soft" : "border-danger/25 bg-danger-soft")}>
                      <p className={cn("flex items-center gap-2 font-semibold", m.correct ? "text-success" : "text-danger")}>
                        {m.correct ? <CheckCircle2 className="h-4 w-4" /> : <XCircle className="h-4 w-4" />}
                        {m.correct ? "Correct!" : m.response === "(skipped)" ? "Here's the solution" : "Not quite."}
                        <span className="ml-auto text-xs font-normal text-muted tnum">{m.timeSec}s</span>
                      </p>
                      {!m.correct && (
                        <p className="mt-1.5 text-foreground/80">
                          Correct answer: <strong className="text-foreground">{answerLabel(m.q)}</strong>
                        </p>
                      )}
                      <div className="mt-2.5 rounded-xl bg-surface/80 p-3 leading-relaxed text-foreground/85">
                        <p className="mb-1 text-[11px] font-semibold uppercase tracking-wider text-muted">Explanation</p>
                        {m.q.explanation}
                      </div>
                      {m.timeSec > m.q.avgTimeSec * 1.5 && m.correct && (
                        <p className="mt-2 text-xs text-muted">Tip: you took {m.timeSec}s vs a {m.q.avgTimeSec}s average. Try recalling the formula before computing.</p>
                      )}
                      <div className="mt-3 flex flex-wrap gap-2">
                        <Button size="sm" onClick={newQuestion}>
                          Next question <SkipForward className="h-3.5 w-3.5" />
                        </Button>
                        <BookmarkButton id={m.q.id} />
                      </div>
                    </div>
                  )}
                </div>
              </div>
            );
          })}
          {typing && (
            <div className="flex gap-2.5" role="status" aria-label="Tutor is typing">
              <BrandIcon className="h-8 w-8 shrink-0 rounded-lg" />
              <div className="flex items-center gap-1 rounded-2xl rounded-tl-sm border border-border bg-surface px-4 py-3.5">
                {[0, 1, 2].map((i) => (
                  <span key={i} className="h-1.5 w-1.5 animate-bounce rounded-full bg-muted" style={{ animationDelay: `${i * 120}ms` }} />
                ))}
              </div>
            </div>
          )}
        </div>

        {/* Composer */}
        <div className="border-t border-border p-3 sm:p-4">
          <div className="mb-2.5 flex flex-wrap gap-2">
            <Button size="xs" variant="secondary" onClick={hint} disabled={!current || current.answered}>
              <Lightbulb className="h-3.5 w-3.5" /> Hint {current && !current.answered ? `(${3 - current.hintsUsed} left)` : ""}
            </Button>
            <Button size="xs" variant="secondary" onClick={reveal} disabled={!current || current.answered}>
              Show solution
            </Button>
            <Button size="xs" variant="secondary" onClick={newQuestion}>
              <RefreshCw className="h-3.5 w-3.5" /> New question
            </Button>
          </div>
          <form onSubmit={ask} className="flex items-center gap-2">
            <label htmlFor="tutor-input" className="sr-only">
              Ask the tutor
            </label>
            <Input id="tutor-input" value={input} onChange={(e) => setInput(e.target.value)} placeholder="Ask why, request a hint, or type “next”…" className="h-11" autoComplete="off" />
            <Button type="submit" size="icon" className="h-11 w-11" aria-label="Send message" disabled={!input.trim()}>
              <ArrowUp className="h-4 w-4" />
            </Button>
          </form>
          <p className="mt-2 text-center text-[11px] text-muted">AI explanations are reviewed by faculty, but can still make mistakes. Report anything that looks wrong.</p>
        </div>
      </Card>

      {/* Session panel */}
      <div className="space-y-4">
        <Card>
          <p className="text-sm font-semibold">This session</p>
          <div className="mt-4 flex items-center gap-4">
            <ProgressRing value={accuracy} size={88} stroke={8} barClassName={accuracy >= 60 || !stats.answered ? "stroke-primary" : "stroke-warning"} label={`Accuracy ${accuracy}%`}>
              <span className="text-lg font-semibold tnum">{accuracy}%</span>
            </ProgressRing>
            <dl className="grid flex-1 grid-cols-2 gap-3 text-sm">
              <div>
                <dt className="text-xs text-muted">Answered</dt>
                <dd className="font-semibold tnum">{stats.answered}</dd>
              </div>
              <div>
                <dt className="text-xs text-muted">Correct</dt>
                <dd className="font-semibold tnum">{stats.correct}</dd>
              </div>
              <div>
                <dt className="text-xs text-muted">Streak</dt>
                <dd className="flex items-center gap-1 font-semibold tnum">
                  <Zap className="h-3.5 w-3.5 text-[#e8970c]" /> {stats.streak}
                </dd>
              </div>
              <div>
                <dt className="text-xs text-muted">Hints</dt>
                <dd className="font-semibold tnum">{stats.hints}</dd>
              </div>
            </dl>
          </div>
        </Card>
        <Card>
          <p className="flex items-center gap-2 text-sm font-semibold">
            <Target className="h-4 w-4 text-primary" /> {chapter}
          </p>
          <div className="mt-3 flex items-end justify-between">
            <div>
              <p className="text-xs text-muted">Mastery</p>
              <p className="text-2xl font-semibold tnum">{sessionMastery}%</p>
            </div>
            {mastery && sessionMastery !== mastery.mastery && (
              <Badge tone={sessionMastery > mastery.mastery ? "success" : "danger"}>
                {sessionMastery > mastery.mastery ? "+" : ""}
                {sessionMastery - mastery.mastery}% this session
              </Badge>
            )}
          </div>
          <ul className="mt-4 space-y-1.5 text-xs text-muted">
            {CHAPTERS.find((c) => c.name === chapter)?.topics.map((t) => (
              <li key={t} className="flex items-center gap-2">
                <span className="h-1 w-1 rounded-full bg-border-strong" /> {t}
              </li>
            ))}
          </ul>
        </Card>
        <Card className="bg-gradient-to-br from-primary-soft to-surface">
          <p className="flex items-center gap-2 text-sm font-semibold">
            <Sparkles className="h-4 w-4 text-primary" /> Try asking
          </p>
          <ul className="mt-3 space-y-2">
            {["Why doesn't a catalyst change K?", "Explain King's property simply", "When is static friction less than μN?"].map((s) => (
              <li key={s}>
                <button type="button" onClick={() => setInput(s)} className="w-full rounded-lg border border-border bg-surface px-3 py-2 text-left text-xs hover:border-primary/40">
                  {s}
                </button>
              </li>
            ))}
          </ul>
          <p className="mt-3 text-[11px] text-muted">{store.bookmarks.length} questions bookmarked</p>
        </Card>
      </div>
    </div>
  );
}

function BookmarkButton({ id }: { id: string }) {
  const store = useStudentStore();
  const toast = useToast();
  const saved = store.bookmarks.some((b) => b.id === id);
  return (
    <Button
      size="sm"
      variant="secondary"
      aria-pressed={saved}
      onClick={() => {
        const added = store.toggleBookmark(id);
        toast({ title: added ? "Bookmarked" : "Bookmark removed", description: id });
      }}
    >
      {saved ? <BookmarkCheck className="h-3.5 w-3.5 text-primary" /> : <Bookmark className="h-3.5 w-3.5" />}
      {saved ? "Saved" : "Bookmark"}
    </Button>
  );
}

function QuestionBubble({
  m,
  current,
  selected,
  setSelected,
  numeric,
  setNumeric,
  onSubmit,
}: {
  m: Extract<Msg, { kind: "question" }>;
  current: { q: Question; answered: boolean } | null;
  selected: number[];
  setSelected: (s: number[]) => void;
  numeric: string;
  setNumeric: (s: string) => void;
  onSubmit: () => void;
}) {
  const active = current?.q.id === m.q.id && !current.answered;
  const q = m.q;
  return (
    <div className="rounded-2xl rounded-tl-sm border border-border bg-surface p-4 shadow-card">
      <div className="mb-2 flex flex-wrap items-center gap-1.5">
        <Badge tone="primary">Q{m.index}</Badge>
        <Badge tone={q.difficulty === "Hard" ? "danger" : q.difficulty === "Medium" ? "warning" : "success"}>{q.difficulty}</Badge>
        <Badge tone="outline">{q.type}</Badge>
        <span className="text-[11px] text-muted">{q.topic}</span>
      </div>
      <p className="text-[15px] leading-relaxed">{q.text}</p>
      {q.options && (
        <div className="mt-3 space-y-2" role={q.type === "MCQ" ? "radiogroup" : "group"} aria-label="Answer options">
          {q.options.map((o, i) => {
            const on = selected.includes(i);
            return (
              <button
                key={i}
                type="button"
                role={q.type === "MCQ" ? "radio" : "checkbox"}
                aria-checked={on}
                disabled={!active}
                onClick={() => setSelected(q.type === "MCQ" ? [i] : on ? selected.filter((x) => x !== i) : [...selected, i])}
                className={cn(
                  "flex w-full items-center gap-3 rounded-xl border px-3 py-2.5 text-left text-sm transition-colors disabled:cursor-default",
                  on ? "border-primary bg-primary-soft" : "border-border hover:border-border-strong hover:bg-surface-muted/60",
                  !active && "opacity-75",
                )}
              >
                <span className={cn("grid h-6 w-6 shrink-0 place-items-center text-xs font-semibold", q.type === "MCQ" ? "rounded-full" : "rounded-md", on ? "bg-primary text-white" : "bg-surface-muted text-muted")}>
                  {String.fromCharCode(65 + i)}
                </span>
                {o}
              </button>
            );
          })}
        </div>
      )}
      {q.type === "Numeric" && (
        <div className="mt-3">
          <label htmlFor={`num-${m.id}`} className="sr-only">
            Numeric answer
          </label>
          <Input
            id={`num-${m.id}`}
            inputMode="decimal"
            placeholder="Enter a number"
            value={active ? numeric : ""}
            disabled={!active}
            onChange={(e) => setNumeric(e.target.value.replace(/[^0-9.\-]/g, ""))}
            onKeyDown={(e) => e.key === "Enter" && onSubmit()}
            className="max-w-48"
          />
        </div>
      )}
      {active && (
        <div className="mt-4 flex items-center justify-between gap-2">
          <p className="text-[11px] text-muted">{q.type === "Multi-select" ? "Select all that apply" : `+${q.marks} / −${q.negative} in the exam`}</p>
          <Button size="sm" onClick={onSubmit}>
            Check answer
          </Button>
        </div>
      )}
    </div>
  );
}
