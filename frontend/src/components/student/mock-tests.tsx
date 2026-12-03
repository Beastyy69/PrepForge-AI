"use client";

import {
  AlarmClock,
  ArrowLeft,
  BarChart3,
  Bookmark,
  CalendarClock,
  CheckCircle2,
  ChevronLeft,
  ChevronRight,
  CircleDashed,
  Clock,
  Eraser,
  Flag,
  Info,
  ListChecks,
  Lock,
  Play,
  RotateCcw,
  Trophy,
  Users,
  XCircle,
} from "lucide-react";
import { useCallback, useEffect, useMemo, useState } from "react";
import { Bar, BarChart, CartesianGrid, Cell, ResponsiveContainer, Tooltip as RTooltip, XAxis, YAxis } from "recharts";
import { axisProps, ChartFrame, ChartTooltip, gridProps, SERIES } from "@/components/charts/chart-kit";
import {
  Alert,
  Badge,
  Button,
  Card,
  Checkbox,
  ConfirmDialog,
  Dialog,
  EmptyState,
  Input,
  KpiCard,
  LinkButton,
  PageHeader,
  Progress,
  ProgressRing,
  SectionTitle,
  Tabs,
  Tooltip,
  useToast,
} from "@/components/ui";
import { answerLabel, isCorrect, type Question, QUESTIONS } from "@/lib/mock/questions";
import { MOCK_HISTORY, MOCK_TESTS, type MockTestCard, fmtDay } from "@/lib/mock/student";
import { useStudentStore } from "@/lib/mock/student-store";
import { cn, formatDuration } from "@/lib/utils";

type Response = number | number[] | string | undefined;
type Status = "not-visited" | "not-answered" | "answered" | "review" | "answered-review";

const TEST_FILTERS: Record<string, (q: Question) => boolean> = {
  "jee-mini-mock": (q) => q.exam === "JEE Main" && q.type !== "Descriptive",
  "phy-rot": (q) => q.subject === "Physics" && q.type !== "Descriptive",
  "che-eq": (q) => q.subject === "Chemistry" && q.type !== "Descriptive",
  "mat-calc": (q) => q.subject === "Mathematics" && q.type !== "Descriptive",
};

const SECTION_ORDER = ["Physics", "Chemistry", "Mathematics", "Biology"];

function questionsFor(test: MockTestCard) {
  const f = TEST_FILTERS[test.id] ?? TEST_FILTERS["jee-mini-mock"];
  return QUESTIONS.filter(f).sort((a, b) => SECTION_ORDER.indexOf(a.subject) - SECTION_ORDER.indexOf(b.subject));
}

function statusOf(i: number, visited: Set<number>, responses: Response[], review: Set<number>): Status {
  const answered = responses[i] !== undefined && responses[i] !== "" && !(Array.isArray(responses[i]) && !(responses[i] as number[]).length);
  if (review.has(i)) return answered ? "answered-review" : "review";
  if (answered) return "answered";
  return visited.has(i) ? "not-answered" : "not-visited";
}

const STATUS_STYLE: Record<Status, string> = {
  "not-visited": "border border-border bg-surface text-muted",
  "not-answered": "bg-danger text-white",
  answered: "bg-success text-white",
  review: "bg-[#6d4fe0] text-white",
  "answered-review": "bg-[#6d4fe0] text-white ring-2 ring-success ring-offset-1 ring-offset-surface",
};
const STATUS_LABEL: Record<Status, string> = {
  "not-visited": "Not visited",
  "not-answered": "Not answered",
  answered: "Answered",
  review: "Marked for review",
  "answered-review": "Answered & marked",
};

type Stage = { kind: "list" } | { kind: "instructions"; test: MockTestCard } | { kind: "attempt"; test: MockTestCard } | { kind: "result"; test: MockTestCard; questions: Question[]; responses: Response[]; timeTaken: number; times: number[] };

export function MockTests() {
  const [stage, setStage] = useState<Stage>({ kind: "list" });
  if (stage.kind === "instructions") return <Instructions test={stage.test} onBack={() => setStage({ kind: "list" })} onStart={() => setStage({ kind: "attempt", test: stage.test })} />;
  if (stage.kind === "attempt")
    return <Attempt test={stage.test} onExit={() => setStage({ kind: "list" })} onSubmit={(r) => setStage({ kind: "result", test: stage.test, ...r })} />;
  if (stage.kind === "result") return <Result {...stage} onBack={() => setStage({ kind: "list" })} onRetake={() => setStage({ kind: "instructions", test: stage.test })} />;
  return <TestList onOpen={(t) => setStage({ kind: "instructions", test: t })} />;
}

/* --------------------------------- List --------------------------------- */

function TestList({ onOpen }: { onOpen: (t: MockTestCard) => void }) {
  const [tab, setTab] = useState<"available" | "scheduled" | "completed">("available");
  const toast = useToast();
  const lists = {
    available: MOCK_TESTS.filter((t) => t.status === "Available" || t.status === "Locked"),
    scheduled: MOCK_TESTS.filter((t) => t.status === "Scheduled"),
    completed: MOCK_TESTS.filter((t) => t.status === "Completed"),
  };
  const last = MOCK_HISTORY.filter((m) => m.total === 300);
  const best = Math.max(...last.map((m) => m.score));
  return (
    <>
      <PageHeader eyebrow="Mock tests" title="Test under real exam conditions" description="Official marking schemes, a question palette, mark-for-review and instant results with explanations." />
      <div className="mb-6 grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <KpiCard label="Mocks taken" value={MOCK_HISTORY.length} hint="7 full · 1 chapter" icon={ListChecks} />
        <KpiCard label="Best full-mock score" value={`${best}/300`} delta={Math.round(((best - last[0].score) / last[0].score) * 100)} hint="since Mock 01" icon={Trophy} />
        <KpiCard label="Average accuracy" value={`${Math.round(last.reduce((a, m) => a + m.accuracy, 0) / last.length)}%`} hint="last 7 full mocks" icon={CheckCircle2} />
        <KpiCard label="Next scheduled" value="Sun, 6 Dec" hint="Full Mock 08 · 9:00 AM" icon={CalendarClock} />
      </div>
      <Tabs
        label="Mock test lists"
        value={tab}
        onChange={setTab}
        items={[
          { value: "available", label: "Available", count: lists.available.length },
          { value: "scheduled", label: "Scheduled", count: lists.scheduled.length },
          { value: "completed", label: "Completed", count: lists.completed.length },
        ]}
        className="mb-5"
      />
      {lists[tab].length === 0 ? (
        <EmptyState icon={ListChecks} title="Nothing here yet" />
      ) : (
        <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
          {lists[tab].map((t) => (
            <Card key={t.id} className="flex flex-col">
              <div className="flex items-start justify-between gap-3">
                <Badge tone={t.kind === "Full mock" ? "primary" : t.kind === "PYQ pattern" ? "accent" : "neutral"}>{t.kind}</Badge>
                {t.status === "Locked" ? (
                  <Badge tone="outline">
                    <Lock className="mr-1 h-3 w-3" /> Pro+
                  </Badge>
                ) : (
                  <span className="flex items-center gap-1 text-xs text-muted">
                    <Users className="h-3.5 w-3.5" /> {t.attempts.toLocaleString("en-IN")}
                  </span>
                )}
              </div>
              <h3 className="mt-3 font-semibold leading-snug">{t.name}</h3>
              <p className="mt-0.5 text-xs text-muted">{t.exam} pattern</p>
              <dl className="mt-4 grid grid-cols-3 gap-2 rounded-xl bg-surface-muted/70 p-3 text-center">
                <div>
                  <dt className="text-[11px] text-muted">Questions</dt>
                  <dd className="text-sm font-semibold tnum">{t.questions}</dd>
                </div>
                <div>
                  <dt className="text-[11px] text-muted">Duration</dt>
                  <dd className="text-sm font-semibold tnum">{t.durationMin}m</dd>
                </div>
                <div>
                  <dt className="text-[11px] text-muted">Marks</dt>
                  <dd className="text-sm font-semibold tnum">{t.marks}</dd>
                </div>
              </dl>
              <div className="mt-auto pt-4">
                {t.status === "Available" && (
                  <Button className="w-full" onClick={() => onOpen(t)}>
                    <Play className="h-4 w-4" /> Start test
                  </Button>
                )}
                {t.status === "Scheduled" && (
                  <Button variant="secondary" className="w-full" onClick={() => toast({ tone: "info", title: "Reminder set", description: `We'll notify you 30 minutes before ${t.name} on ${fmtDay(t.scheduled!)}.` })}>
                    <AlarmClock className="h-4 w-4" /> Opens {fmtDay(t.scheduled!)} · Remind me
                  </Button>
                )}
                {t.status === "Completed" && (
                  <div className="flex items-center gap-2">
                    <div className="flex-1">
                      <p className="text-xs text-muted">Your score</p>
                      <p className="font-semibold tnum">
                        {t.bestScore}/{t.marks}
                      </p>
                    </div>
                    <LinkButton href="/dashboard/analytics" variant="secondary" size="sm">
                      <BarChart3 className="h-3.5 w-3.5" /> Analysis
                    </LinkButton>
                  </div>
                )}
                {t.status === "Locked" && (
                  <LinkButton href="/pricing" variant="secondary" className="w-full">
                    Upgrade to unlock
                  </LinkButton>
                )}
              </div>
            </Card>
          ))}
        </div>
      )}
    </>
  );
}

/* ------------------------------ Instructions ------------------------------ */

function Instructions({ test, onBack, onStart }: { test: MockTestCard; onBack: () => void; onStart: () => void }) {
  const [agree, setAgree] = useState(false);
  const qs = questionsFor(test);
  const sections = Array.from(new Set(qs.map((q) => q.subject)));
  return (
    <div className="mx-auto max-w-3xl">
      <Button variant="ghost" size="sm" onClick={onBack} className="mb-4">
        <ArrowLeft className="h-4 w-4" /> All tests
      </Button>
      <Card className="p-6 sm:p-8">
        <Badge tone="primary">{test.kind}</Badge>
        <h1 className="mt-3 text-2xl font-semibold tracking-tight">{test.name}</h1>
        <div className="mt-5 grid grid-cols-2 gap-3 sm:grid-cols-4">
          {[
            ["Questions", qs.length],
            ["Duration", `${test.durationMin} min`],
            ["Max marks", qs.reduce((a, q) => a + q.marks, 0)],
            ["Sections", sections.length],
          ].map(([l, v]) => (
            <div key={l as string} className="rounded-xl border border-border p-3">
              <p className="text-xs text-muted">{l}</p>
              <p className="mt-0.5 font-semibold tnum">{v}</p>
            </div>
          ))}
        </div>
        <h2 className="mt-7 text-sm font-semibold">Instructions</h2>
        <ul className="mt-3 space-y-2.5 text-sm text-foreground/80">
          {[
            "MCQs: +4 for a correct answer, −1 for a wrong answer. Numeric and multi-select: +4 correct, no negative marking (multi-select: −2 for a wrong selection).",
            "The timer starts when you click Start and cannot be paused. The test submits automatically when time runs out.",
            "Use the question palette to jump between questions. You can mark any question for review and come back to it.",
            "Answers marked for review are still evaluated if an option is selected.",
            "Don't refresh or close the tab — in this demo your progress is kept only in this browser window.",
          ].map((t) => (
            <li key={t} className="flex gap-2.5">
              <Info className="mt-0.5 h-4 w-4 shrink-0 text-primary" />
              {t}
            </li>
          ))}
        </ul>
        <div className="mt-6 flex flex-wrap gap-2">
          {(Object.keys(STATUS_LABEL) as Status[]).map((s) => (
            <span key={s} className="flex items-center gap-1.5 text-xs text-muted">
              <span className={cn("h-4 w-4 rounded", STATUS_STYLE[s])} /> {STATUS_LABEL[s]}
            </span>
          ))}
        </div>
        <div className="mt-7 flex flex-col gap-4 border-t border-border pt-6 sm:flex-row sm:items-center sm:justify-between">
          <Checkbox checked={agree} onChange={setAgree} label="I have read the instructions and I'm ready to begin" />
          <Button size="lg" disabled={!agree} onClick={onStart}>
            <Play className="h-4 w-4" /> Start test
          </Button>
        </div>
      </Card>
    </div>
  );
}

/* -------------------------------- Attempt -------------------------------- */

function Attempt({ test, onExit, onSubmit }: { test: MockTestCard; onExit: () => void; onSubmit: (r: { questions: Question[]; responses: Response[]; timeTaken: number; times: number[] }) => void }) {
  const questions = useMemo(() => questionsFor(test), [test]);
  const total = test.durationMin * 60;
  const [index, setIndex] = useState(0);
  const [responses, setResponses] = useState<Response[]>(() => Array(questions.length).fill(undefined));
  const [visited, setVisited] = useState<Set<number>>(() => new Set([0]));
  const [review, setReview] = useState<Set<number>>(() => new Set());
  const [left, setLeft] = useState(total);
  const [times, setTimes] = useState<number[]>(() => Array(questions.length).fill(0));
  const [confirm, setConfirm] = useState(false);
  const [exitConfirm, setExitConfirm] = useState(false);
  const [paletteOpen, setPaletteOpen] = useState(false);
  const q = questions[index];
  const sections = Array.from(new Set(questions.map((x) => x.subject)));

  const finish = useCallback(() => {
    onSubmit({ questions, responses, timeTaken: total - left, times });
  }, [onSubmit, questions, responses, total, left, times]);

  useEffect(() => {
    const t = window.setInterval(() => {
      setLeft((l) => Math.max(0, l - 1));
      setTimes((arr) => arr.map((v, i) => (i === index ? v + 1 : v)));
    }, 1000);
    return () => window.clearInterval(t);
  }, [index]);

  useEffect(() => {
    if (left === 0) finish();
  }, [left, finish]);

  useEffect(() => {
    const warn = (e: BeforeUnloadEvent) => e.preventDefault();
    window.addEventListener("beforeunload", warn);
    return () => window.removeEventListener("beforeunload", warn);
  }, []);

  function go(i: number) {
    if (i < 0 || i >= questions.length) return;
    setIndex(i);
    setVisited((v) => new Set(v).add(i));
    setPaletteOpen(false);
  }

  function setResponse(r: Response) {
    setResponses((all) => all.map((v, i) => (i === index ? r : v)));
  }

  function toggleReview() {
    setReview((s) => {
      const n = new Set(s);
      if (n.has(index)) n.delete(index);
      else n.add(index);
      return n;
    });
    go(index + 1 < questions.length ? index + 1 : index);
  }

  const statuses = questions.map((_, i) => statusOf(i, visited, responses, review));
  const counts = (Object.keys(STATUS_LABEL) as Status[]).reduce((a, s) => ({ ...a, [s]: statuses.filter((x) => x === s).length }), {} as Record<Status, number>);
  const answeredCount = counts.answered + counts["answered-review"];
  const r = responses[index];
  const low = left < 300;

  const palette = (
    <div>
      <div className="grid grid-cols-2 gap-x-3 gap-y-1.5 text-[11px] text-muted">
        {(Object.keys(STATUS_LABEL) as Status[]).map((s) => (
          <span key={s} className="flex items-center gap-1.5">
            <span className={cn("grid h-4 w-4 place-items-center rounded text-[9px] tnum", STATUS_STYLE[s])}>{counts[s]}</span>
            {STATUS_LABEL[s]}
          </span>
        ))}
      </div>
      {sections.map((s) => (
        <div key={s} className="mt-4">
          <p className="mb-2 text-xs font-semibold">{s}</p>
          <div className="grid grid-cols-6 gap-1.5">
            {questions.map((x, i) =>
              x.subject !== s ? null : (
                <button
                  key={x.id}
                  type="button"
                  onClick={() => go(i)}
                  aria-label={`Question ${i + 1}: ${STATUS_LABEL[statuses[i]]}`}
                  aria-current={i === index ? "step" : undefined}
                  className={cn("grid h-8 place-items-center rounded-md text-xs font-medium tnum transition-transform hover:scale-105", STATUS_STYLE[statuses[i]], i === index && "outline outline-2 outline-offset-2 outline-primary")}
                >
                  {i + 1}
                </button>
              ),
            )}
          </div>
        </div>
      ))}
    </div>
  );

  return (
    <div className="-mx-4 -my-6 flex min-h-[calc(100vh-4rem)] flex-col sm:-mx-6 lg:-mx-8 lg:-my-8">
      {/* Test header */}
      <div className="sticky top-16 z-30 flex flex-wrap items-center gap-3 border-b border-border bg-surface px-4 py-3 sm:px-6">
        <div className="min-w-0 flex-1">
          <p className="truncate text-sm font-semibold">{test.name}</p>
          <p className="text-xs text-muted tnum">
            {answeredCount} of {questions.length} answered
          </p>
        </div>
        <div
          className={cn("flex items-center gap-2 rounded-lg px-3 py-1.5 font-mono text-sm font-semibold tnum", low ? "animate-pulse bg-danger-soft text-danger" : "bg-primary-soft text-primary")}
          role="timer"
          aria-label={`Time left ${formatDuration(left)}`}
        >
          <Clock className="h-4 w-4" /> {formatDuration(left)}
        </div>
        <Button variant="secondary" size="sm" className="xl:hidden" onClick={() => setPaletteOpen(true)}>
          <ListChecks className="h-4 w-4" /> Palette
        </Button>
        <Button variant="ghost" size="sm" onClick={() => setExitConfirm(true)}>
          Exit
        </Button>
        <Button size="sm" onClick={() => setConfirm(true)}>
          Submit test
        </Button>
        <Progress value={(answeredCount / questions.length) * 100} className="absolute inset-x-0 bottom-0 h-0.5 rounded-none" label="Answered progress" />
      </div>

      <div className="flex flex-1 flex-col xl:flex-row">
        <div className="flex-1 p-4 sm:p-6 lg:p-8">
          <div className="mb-4 flex flex-wrap gap-2">
            {sections.map((s) => {
              const first = questions.findIndex((x) => x.subject === s);
              return (
                <button
                  key={s}
                  type="button"
                  onClick={() => go(first)}
                  className={cn("rounded-full px-3 py-1 text-xs font-medium", q.subject === s ? "bg-foreground text-background" : "bg-surface-muted text-muted hover:text-foreground")}
                >
                  {s}
                </button>
              );
            })}
          </div>
          <Card className="mx-auto max-w-3xl p-5 sm:p-7">
            <div className="flex flex-wrap items-center gap-2">
              <span className="text-sm font-semibold">Question {index + 1}</span>
              <Badge tone="outline">{q.type}</Badge>
              <span className="text-xs text-muted">
                +{q.marks} / −{q.negative}
              </span>
              <span className="ml-auto flex items-center gap-1 text-xs text-muted tnum">
                <Clock className="h-3 w-3" /> {formatDuration(times[index])} on this question
              </span>
            </div>
            <p className="mt-4 text-[16px] leading-relaxed">{q.text}</p>
            {q.options && (
              <div className="mt-5 space-y-2.5" role={q.type === "MCQ" ? "radiogroup" : "group"} aria-label="Options">
                {q.options.map((o, i) => {
                  const on = q.type === "MCQ" ? r === i : Array.isArray(r) && r.includes(i);
                  return (
                    <button
                      key={i}
                      type="button"
                      role={q.type === "MCQ" ? "radio" : "checkbox"}
                      aria-checked={on}
                      onClick={() => {
                        if (q.type === "MCQ") setResponse(i);
                        else {
                          const cur = Array.isArray(r) ? r : [];
                          setResponse(on ? cur.filter((x) => x !== i) : [...cur, i]);
                        }
                      }}
                      className={cn("flex w-full items-center gap-3 rounded-xl border px-4 py-3 text-left text-sm transition-colors", on ? "border-primary bg-primary-soft" : "border-border hover:bg-surface-muted/60")}
                    >
                      <span className={cn("grid h-7 w-7 shrink-0 place-items-center text-xs font-semibold", q.type === "MCQ" ? "rounded-full" : "rounded-md", on ? "bg-primary text-white" : "bg-surface-muted text-muted")}>
                        {String.fromCharCode(65 + i)}
                      </span>
                      {o}
                    </button>
                  );
                })}
              </div>
            )}
            {q.type === "Numeric" && (
              <div className="mt-5 max-w-xs">
                <label htmlFor="numeric-answer" className="text-sm font-medium">
                  Your answer
                </label>
                <Input id="numeric-answer" inputMode="decimal" className="mt-1.5" placeholder="Enter a numeric value" value={typeof r === "string" ? r : ""} onChange={(e) => setResponse(e.target.value.replace(/[^0-9.\-]/g, ""))} />
              </div>
            )}
            <div className="mt-7 flex flex-wrap items-center gap-2 border-t border-border pt-5">
              <Button variant="secondary" size="sm" onClick={() => go(index - 1)} disabled={index === 0}>
                <ChevronLeft className="h-4 w-4" /> Previous
              </Button>
              <Button variant="ghost" size="sm" onClick={() => setResponse(undefined)}>
                <Eraser className="h-4 w-4" /> Clear
              </Button>
              <Button variant="secondary" size="sm" onClick={toggleReview} className={cn(review.has(index) && "border-[#6d4fe0] text-[#6d4fe0]")}>
                <Flag className="h-4 w-4" /> {review.has(index) ? "Unmark review" : "Mark for review & next"}
              </Button>
              <Button size="sm" className="ml-auto" onClick={() => (index === questions.length - 1 ? setConfirm(true) : go(index + 1))}>
                {index === questions.length - 1 ? "Save & finish" : "Save & next"} <ChevronRight className="h-4 w-4" />
              </Button>
            </div>
          </Card>
        </div>
        <aside className="hidden w-80 shrink-0 border-l border-border bg-surface p-5 xl:block">
          <p className="mb-3 text-sm font-semibold">Question palette</p>
          {palette}
        </aside>
      </div>

      <Dialog open={paletteOpen} onClose={() => setPaletteOpen(false)} title="Question palette">
        {palette}
      </Dialog>
      <Dialog
        open={confirm}
        onClose={() => setConfirm(false)}
        title="Submit your test?"
        description="You won't be able to change answers after submitting."
        footer={
          <>
            <Button variant="secondary" onClick={() => setConfirm(false)}>
              Keep working
            </Button>
            <Button onClick={finish}>Submit now</Button>
          </>
        }
      >
        <div className="grid grid-cols-2 gap-3">
          {(
            [
              ["Answered", answeredCount, "text-success"],
              ["Not answered", counts["not-answered"] + counts["not-visited"] + counts.review, "text-danger"],
              ["Marked for review", counts.review + counts["answered-review"], "text-[#6d4fe0]"],
              ["Time left", formatDuration(left), "text-primary"],
            ] as const
          ).map(([l, v, c]) => (
            <div key={l} className="rounded-xl border border-border p-3">
              <p className="text-xs text-muted">{l}</p>
              <p className={cn("mt-0.5 text-xl font-semibold tnum", c)}>{v}</p>
            </div>
          ))}
        </div>
        {counts["not-visited"] > 0 && (
          <Alert tone="warning" className="mt-4">
            {counts["not-visited"]} questions haven&apos;t been opened yet.
          </Alert>
        )}
      </Dialog>
      <ConfirmDialog open={exitConfirm} onClose={() => setExitConfirm(false)} onConfirm={onExit} tone="danger" title="Leave this test?" description="Your answers will be discarded and this attempt won't count." confirmLabel="Leave test" />
    </div>
  );
}

/* --------------------------------- Result --------------------------------- */

function score(q: Question, r: Response) {
  const ok = isCorrect(q, r);
  if (ok === null) return 0;
  return ok ? q.marks : -q.negative;
}

function Result({ test, questions, responses, timeTaken, times, onBack, onRetake }: { test: MockTestCard; questions: Question[]; responses: Response[]; timeTaken: number; times: number[]; onBack: () => void; onRetake: () => void }) {
  const [filter, setFilter] = useState<"all" | "correct" | "incorrect" | "unattempted">("all");
  const store = useStudentStore();
  const toast = useToast();
  const results = questions.map((q, i) => ({ q, r: responses[i], ok: isCorrect(q, responses[i]), marks: score(q, responses[i]), time: times[i], i }));
  const max = questions.reduce((a, q) => a + q.marks, 0);
  const total = results.reduce((a, x) => a + x.marks, 0);
  const correct = results.filter((x) => x.ok === true).length;
  const incorrect = results.filter((x) => x.ok === false).length;
  const unattempted = results.length - correct - incorrect;
  const accuracy = correct + incorrect ? Math.round((correct / (correct + incorrect)) * 100) : 0;
  const pct = Math.max(0, total) / max;
  const percentile = Math.min(99.9, Math.round((52 + pct * 47) * 10) / 10);
  const sections = Array.from(new Set(questions.map((q) => q.subject))).map((s) => {
    const rs = results.filter((x) => x.q.subject === s);
    return {
      subject: s,
      score: rs.reduce((a, x) => a + x.marks, 0),
      max: rs.reduce((a, x) => a + x.q.marks, 0),
      correct: rs.filter((x) => x.ok === true).length,
      incorrect: rs.filter((x) => x.ok === false).length,
      time: rs.reduce((a, x) => a + x.time, 0),
    };
  });
  const shown = results.filter((x) => (filter === "all" ? true : filter === "correct" ? x.ok === true : filter === "incorrect" ? x.ok === false : x.ok === null));

  return (
    <>
      <PageHeader
        eyebrow="Result"
        title={test.name}
        description={`Submitted just now · time taken ${formatDuration(timeTaken)} of ${test.durationMin}:00`}
        actions={
          <>
            <Button variant="secondary" onClick={onBack}>
              <ArrowLeft className="h-4 w-4" /> All tests
            </Button>
            <Button variant="secondary" onClick={onRetake}>
              <RotateCcw className="h-4 w-4" /> Retake
            </Button>
            <LinkButton href="/dashboard/analytics">
              <BarChart3 className="h-4 w-4" /> Full analytics
            </LinkButton>
          </>
        }
      />
      <div className="grid gap-4 lg:grid-cols-[320px_1fr]">
        <Card className="flex flex-col items-center justify-center text-center">
          <ProgressRing value={pct * 100} size={168} stroke={14} label={`Score ${total} of ${max}`}>
            <div>
              <p className="text-4xl font-semibold tracking-tight tnum">{total}</p>
              <p className="text-sm text-muted tnum">out of {max}</p>
            </div>
          </ProgressRing>
          <p className="mt-4 text-sm font-medium">Estimated percentile</p>
          <p className="text-2xl font-semibold text-primary tnum">{percentile}</p>
          <p className="mt-1 text-xs text-muted">Based on {test.attempts.toLocaleString("en-IN")} attempts</p>
        </Card>
        <div className="space-y-4">
          <div className="grid grid-cols-2 gap-4 md:grid-cols-4">
            <KpiCard label="Correct" value={correct} hint={`+${correct * 4} marks`} icon={CheckCircle2} />
            <KpiCard label="Incorrect" value={incorrect} hint={`${results.filter((x) => x.ok === false).reduce((a, x) => a + x.marks, 0)} marks`} icon={XCircle} />
            <KpiCard label="Unattempted" value={unattempted} hint="0 marks" icon={CircleDashed} />
            <KpiCard label="Accuracy" value={`${accuracy}%`} hint="of attempted" icon={Trophy} />
          </div>
          <Card>
            <SectionTitle title="Score breakdown by section" description="Marks scored vs maximum per section" />
            <ChartFrame summary={sections.map((s) => `${s.subject} ${s.score} of ${s.max}`).join(", ")} height={200}>
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={sections} layout="vertical" margin={{ left: 8, right: 24 }}>
                  <CartesianGrid {...gridProps} horizontal={false} vertical />
                  <XAxis type="number" {...axisProps} domain={[Math.min(0, ...sections.map((s) => s.score)), Math.max(...sections.map((s) => s.max))]} />
                  <YAxis type="category" dataKey="subject" {...axisProps} width={92} />
                  <RTooltip cursor={{ fill: "var(--surface-muted)" }} content={<ChartTooltip unit=" marks" />} />
                  <Bar dataKey="score" name="Score" radius={[0, 4, 4, 0]} maxBarSize={22}>
                    {sections.map((s) => (
                      <Cell key={s.subject} fill={SERIES[s.subject as keyof typeof SERIES] ?? SERIES.primary} />
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </ChartFrame>
            <div className="mt-2 overflow-x-auto">
              <table className="w-full min-w-[480px] text-sm">
                <thead>
                  <tr className="text-left text-xs text-muted">
                    <th className="py-2 font-medium">Section</th>
                    <th className="py-2 font-medium">Score</th>
                    <th className="py-2 font-medium">Correct</th>
                    <th className="py-2 font-medium">Incorrect</th>
                    <th className="py-2 font-medium">Time</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-border">
                  {sections.map((s) => (
                    <tr key={s.subject}>
                      <td className="py-2 font-medium">{s.subject}</td>
                      <td className="py-2 tnum">
                        {s.score}/{s.max}
                      </td>
                      <td className="py-2 text-success tnum">{s.correct}</td>
                      <td className="py-2 text-danger tnum">{s.incorrect}</td>
                      <td className="py-2 tnum">{formatDuration(s.time)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </Card>
        </div>
      </div>

      <Card className="mt-4">
        <SectionTitle title="Answer review" description="Every question with your response, the correct answer and an explanation" />
        <Tabs
          label="Filter review"
          variant="pill"
          value={filter}
          onChange={setFilter}
          className="mb-4"
          items={[
            { value: "all", label: "All", count: results.length },
            { value: "correct", label: "Correct", count: correct },
            { value: "incorrect", label: "Incorrect", count: incorrect },
            { value: "unattempted", label: "Unattempted", count: unattempted },
          ]}
        />
        {shown.length === 0 ? (
          <EmptyState title="No questions in this filter" />
        ) : (
          <ul className="space-y-3">
            {shown.map((x) => {
              const saved = store.bookmarks.some((b) => b.id === x.q.id);
              const yours = x.r === undefined || x.r === "" ? "Not attempted" : x.q.type === "MCQ" ? x.q.options?.[x.r as number] : Array.isArray(x.r) ? x.r.map((i) => x.q.options?.[i]).join("; ") : String(x.r);
              return (
                <li key={x.q.id}>
                  <details className="group rounded-xl border border-border open:bg-surface-muted/30">
                    <summary className="flex cursor-pointer list-none items-center gap-3 p-3.5 [&::-webkit-details-marker]:hidden">
                      {x.ok === true ? <CheckCircle2 className="h-5 w-5 shrink-0 text-success" /> : x.ok === false ? <XCircle className="h-5 w-5 shrink-0 text-danger" /> : <CircleDashed className="h-5 w-5 shrink-0 text-muted" />}
                      <span className="w-8 shrink-0 text-xs font-semibold text-muted tnum">Q{x.i + 1}</span>
                      <span className="line-clamp-1 min-w-0 flex-1 text-sm">{x.q.text}</span>
                      <span className={cn("shrink-0 text-xs font-semibold tnum", x.marks > 0 ? "text-success" : x.marks < 0 ? "text-danger" : "text-muted")}>
                        {x.marks > 0 ? "+" : ""}
                        {x.marks}
                      </span>
                      <ChevronRight className="h-4 w-4 shrink-0 text-muted transition-transform group-open:rotate-90" />
                    </summary>
                    <div className="space-y-3 border-t border-border px-4 py-4 text-sm sm:pl-[4.75rem]">
                      <p className="leading-relaxed">{x.q.text}</p>
                      <div className="grid gap-2 sm:grid-cols-2">
                        <p className="rounded-lg bg-surface p-2.5">
                          <span className="block text-xs text-muted">Your answer</span>
                          <span className={cn("font-medium", x.ok === false && "text-danger")}>{yours}</span>
                        </p>
                        <p className="rounded-lg bg-surface p-2.5">
                          <span className="block text-xs text-muted">Correct answer</span>
                          <span className="font-medium text-success">{answerLabel(x.q)}</span>
                        </p>
                      </div>
                      <p className="leading-relaxed text-foreground/80">
                        <strong className="text-foreground">Explanation. </strong>
                        {x.q.explanation}
                      </p>
                      <div className="flex flex-wrap items-center gap-3 text-xs text-muted">
                        <span>
                          {x.q.chapter} · {x.q.difficulty}
                        </span>
                        <span className="tnum">
                          Your time {formatDuration(x.time)} · avg {formatDuration(x.q.avgTimeSec)}
                        </span>
                        <Tooltip content={saved ? "Remove bookmark" : "Save for revision"}>
                          <button
                            type="button"
                            onClick={() => {
                              const added = store.toggleBookmark(x.q.id);
                              toast({ title: added ? "Bookmarked for revision" : "Bookmark removed" });
                            }}
                            className={cn("ml-auto inline-flex items-center gap-1 rounded-md px-2 py-1 hover:bg-surface", saved && "text-primary")}
                            aria-pressed={saved}
                          >
                            <Bookmark className={cn("h-3.5 w-3.5", saved && "fill-current")} /> {saved ? "Saved" : "Bookmark"}
                          </button>
                        </Tooltip>
                      </div>
                    </div>
                  </details>
                </li>
              );
            })}
          </ul>
        )}
      </Card>
    </>
  );
}
