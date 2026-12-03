"use client";

import { CalendarClock, CheckCircle2, ChevronLeft, ChevronRight, Circle, Clock, MoreHorizontal, Pencil, Plus, RotateCcw, Sparkles, Trash2, Wand2 } from "lucide-react";
import { useMemo, useState } from "react";
import {
  Badge,
  Button,
  Card,
  Checkbox,
  ConfirmDialog,
  Dialog,
  EmptyState,
  Field,
  Input,
  Menu,
  PageHeader,
  Progress,
  SegmentedControl,
  Select,
  useToast,
} from "@/components/ui";
import { CHAPTERS } from "@/lib/mock/catalog";
import { type StudyTask, type TaskKind, TODAY_ISO, WEAK_TOPICS, fmtDay, isoDay } from "@/lib/mock/student";
import { useStudentStore } from "@/lib/mock/student-store";
import { cn } from "@/lib/utils";
import { SUBJECT_ICON, SUBJECT_TONE } from "./overview";

type Subject = StudyTask["subject"];
const SUBJECTS: Subject[] = ["Physics", "Chemistry", "Mathematics"];
const KINDS: TaskKind[] = ["Learn", "Practice", "Revise", "Mock test"];
const KIND_TONE: Record<TaskKind, "primary" | "success" | "warning" | "accent"> = { Learn: "primary", Practice: "success", Revise: "warning", "Mock test": "accent" };

function weekStart(offsetWeeks: number) {
  // Monday of the current week (TODAY is Friday) + offset.
  const d = new Date(`${TODAY_ISO}T00:00:00`);
  const dow = (d.getDay() + 6) % 7;
  const diff = Math.round((d.getTime() - new Date(`${TODAY_ISO}T00:00:00`).getTime()) / 86400000) - dow + offsetWeeks * 7;
  return Array.from({ length: 7 }, (_, i) => isoDay(diff + i));
}

type Draft = Omit<StudyTask, "id"> & { id?: string };

const blankDraft = (date = TODAY_ISO): Draft => ({ title: "", subject: "Physics", chapter: "Kinematics", kind: "Practice", date, start: "17:00", durationMin: 45, done: false, priority: "Medium", ai: false });

export function StudyPlan() {
  const store = useStudentStore();
  const toast = useToast();
  const [view, setView] = useState<"week" | "list">("week");
  const [week, setWeek] = useState(0);
  const [filter, setFilter] = useState<Subject[]>(SUBJECTS);
  const [draft, setDraft] = useState<Draft | null>(null);
  const [deleting, setDeleting] = useState<StudyTask | null>(null);
  const [aiOpen, setAiOpen] = useState(false);

  const days = weekStart(week);
  const tasks = useMemo(() => store.tasks.filter((t) => filter.includes(t.subject)), [store.tasks, filter]);
  const weekTasks = tasks.filter((t) => days.includes(t.date));
  const weekDone = weekTasks.filter((t) => t.done).length;
  const weekMinutes = weekTasks.reduce((a, t) => a + t.durationMin, 0);
  const overdue = store.tasks.filter((t) => !t.done && t.date < TODAY_ISO);

  function saveDraft() {
    if (!draft) return;
    if (!draft.title.trim()) {
      toast({ tone: "warning", title: "Add a task title first" });
      return;
    }
    if (draft.id) {
      store.updateTask(draft.id, draft);
      toast({ title: "Task updated", description: `${draft.title} · ${fmtDay(draft.date)} ${draft.start}` });
    } else {
      const { id: _omit, ...rest } = draft;
      void _omit;
      store.addTask(rest);
      toast({ title: "Task added to your plan", description: `${fmtDay(draft.date)} at ${draft.start}` });
    }
    setDraft(null);
  }

  function rescheduleMissed() {
    if (!overdue.length) return;
    overdue.forEach((t, i) => store.updateTask(t.id, { date: isoDay(1 + (i % 3)) }));
    toast({ title: `Rescheduled ${overdue.length} missed task${overdue.length > 1 ? "s" : ""}`, description: "Spread across the next 3 days around your existing load." });
  }

  const taskMenu = (t: StudyTask) => (
    <Menu
      label={`Actions for ${t.title}`}
      width="w-48"
      trigger={(props) => (
        <button {...props} type="button" className="grid h-7 w-7 shrink-0 place-items-center rounded-md text-muted opacity-70 hover:bg-surface-muted hover:opacity-100">
          <MoreHorizontal className="h-4 w-4" />
        </button>
      )}
      items={[
        { label: t.done ? "Mark as not done" : "Mark as done", icon: CheckCircle2, onSelect: () => store.toggleTask(t.id) },
        { label: "Edit / reschedule", icon: Pencil, onSelect: () => setDraft({ ...t }) },
        { label: "Move to tomorrow", icon: CalendarClock, onSelect: () => { store.updateTask(t.id, { date: isoDay(1) }); toast({ title: "Moved to tomorrow", description: t.title }); } },
        { separator: true },
        { label: "Delete", icon: Trash2, tone: "danger", onSelect: () => setDeleting(t) },
      ]}
    />
  );

  return (
    <>
      <PageHeader
        eyebrow="Study plan"
        title="Your plan for JEE Main 2027"
        description="Tasks are sequenced by exam weightage and your mastery. The AI rebalances the week each night."
        actions={
          <>
            <Button variant="secondary" onClick={() => setAiOpen(true)}>
              <Wand2 className="h-4 w-4" /> Generate AI plan
            </Button>
            <Button onClick={() => setDraft(blankDraft())}>
              <Plus className="h-4 w-4" /> Add task
            </Button>
          </>
        }
      />

      {overdue.length > 0 && (
        <div className="mb-5 flex flex-col gap-3 rounded-2xl border border-warning/30 bg-warning-soft p-4 sm:flex-row sm:items-center">
          <CalendarClock className="h-5 w-5 shrink-0 text-warning" />
          <p className="flex-1 text-sm">
            <strong>{overdue.length} missed task{overdue.length > 1 ? "s" : ""}</strong> from earlier this week. Reschedule them into the next few days without overloading any single day.
          </p>
          <Button size="sm" variant="secondary" onClick={rescheduleMissed}>
            <RotateCcw className="h-3.5 w-3.5" /> Reschedule missed
          </Button>
        </div>
      )}

      <div className="mb-5 grid gap-4 sm:grid-cols-3">
        <Card className="p-4">
          <p className="text-[13px] text-muted">This week</p>
          <p className="mt-1 text-xl font-semibold tnum">
            {weekDone}/{weekTasks.length} <span className="text-sm font-normal text-muted">tasks done</span>
          </p>
          <Progress value={(weekDone / Math.max(1, weekTasks.length)) * 100} className="mt-2.5" label="Week completion" />
        </Card>
        <Card className="p-4">
          <p className="text-[13px] text-muted">Planned study time</p>
          <p className="mt-1 text-xl font-semibold tnum">
            {Math.floor(weekMinutes / 60)}h {weekMinutes % 60}m
          </p>
          <p className="mt-1 text-xs text-muted">Target 28h/week · {store.prefs.studyDays.length} study days</p>
        </Card>
        <Card className="p-4">
          <p className="text-[13px] text-muted">Focus this week</p>
          <div className="mt-1.5 flex flex-wrap gap-1.5">
            {WEAK_TOPICS.slice(0, 3).map((w) => (
              <Badge key={w.chapter} tone="danger">
                {w.chapter}
              </Badge>
            ))}
          </div>
          <p className="mt-2 text-xs text-muted">Chosen from your weak-topic analysis</p>
        </Card>
      </div>

      <Card className="p-0">
        <div className="flex flex-col gap-3 border-b border-border p-4 lg:flex-row lg:items-center lg:justify-between">
          <div className="flex items-center gap-2">
            <button type="button" onClick={() => setWeek((w) => w - 1)} className="grid h-8 w-8 place-items-center rounded-lg border border-border hover:bg-surface-muted" aria-label="Previous week">
              <ChevronLeft className="h-4 w-4" />
            </button>
            <button type="button" onClick={() => setWeek((w) => w + 1)} className="grid h-8 w-8 place-items-center rounded-lg border border-border hover:bg-surface-muted" aria-label="Next week">
              <ChevronRight className="h-4 w-4" />
            </button>
            <p className="ml-1 text-sm font-semibold">
              {fmtDay(days[0], { day: "numeric", month: "short" })} – {fmtDay(days[6], { day: "numeric", month: "short", year: "numeric" })}
            </p>
            {week !== 0 && (
              <Button size="xs" variant="ghost" onClick={() => setWeek(0)}>
                Today
              </Button>
            )}
          </div>
          <div className="flex flex-wrap items-center gap-3">
            <div className="flex flex-wrap gap-3" role="group" aria-label="Filter by subject">
              {SUBJECTS.map((s) => (
                <Checkbox key={s} label={s} checked={filter.includes(s)} onChange={(v) => setFilter((f) => (v ? [...f, s] : f.filter((x) => x !== s)))} />
              ))}
            </div>
            <SegmentedControl
              label="Plan view"
              size="sm"
              value={view}
              onChange={setView}
              options={[
                { value: "week", label: "Week" },
                { value: "list", label: "Timeline" },
              ]}
            />
          </div>
        </div>

        {view === "week" ? (
          <div className="scroll-thin overflow-x-auto">
            <div className="grid min-w-[980px] grid-cols-7 divide-x divide-border">
              {days.map((d) => {
                const list = weekTasks.filter((t) => t.date === d).sort((a, b) => a.start.localeCompare(b.start));
                const isToday = d === TODAY_ISO;
                return (
                  <div key={d} className={cn("flex min-h-[420px] flex-col", isToday && "bg-primary-soft/40")}>
                    <div className="flex items-center justify-between px-3 py-2.5">
                      <p className={cn("text-xs font-semibold", isToday ? "text-primary" : "text-muted")}>
                        {fmtDay(d, { weekday: "short" }).toUpperCase()}{" "}
                        <span className={cn("ml-1 inline-grid h-6 w-6 place-items-center rounded-full text-sm tnum", isToday ? "bg-primary text-white" : "text-foreground")}>
                          {fmtDay(d, { day: "numeric" })}
                        </span>
                      </p>
                      <button type="button" onClick={() => setDraft(blankDraft(d))} className="grid h-6 w-6 place-items-center rounded-md text-muted hover:bg-surface hover:text-primary" aria-label={`Add task on ${fmtDay(d)}`}>
                        <Plus className="h-3.5 w-3.5" />
                      </button>
                    </div>
                    <div className="flex-1 space-y-2 px-2 pb-3">
                      {list.map((t) => (
                        <div key={t.id} className={cn("group rounded-xl border border-border bg-surface p-2.5 shadow-card transition-colors hover:border-border-strong", t.done && "opacity-60")}>
                          <div className="flex items-start gap-1.5">
                            <button type="button" onClick={() => store.toggleTask(t.id)} aria-pressed={t.done} aria-label={t.done ? `Mark ${t.title} as not done` : `Mark ${t.title} as done`} className="mt-0.5">
                              {t.done ? <CheckCircle2 className="h-4 w-4 text-success" /> : <Circle className="h-4 w-4 text-border-strong hover:text-primary" />}
                            </button>
                            <p className={cn("min-w-0 flex-1 text-[13px] font-medium leading-snug", t.done && "line-through")}>{t.title}</p>
                            {taskMenu(t)}
                          </div>
                          <div className="mt-2 flex flex-wrap items-center gap-1.5 pl-5">
                            <Badge tone={KIND_TONE[t.kind]} className="text-[10px]">
                              {t.kind}
                            </Badge>
                            <span className="flex items-center gap-1 text-[11px] text-muted tnum">
                              <Clock className="h-3 w-3" /> {t.start} · {t.durationMin}m
                            </span>
                            {t.ai && <Sparkles className="h-3 w-3 text-primary" aria-label="AI-generated" />}
                          </div>
                        </div>
                      ))}
                      {!list.length && <p className="px-1 pt-4 text-center text-[11px] text-muted">Rest day — or add a task</p>}
                    </div>
                  </div>
                );
              })}
            </div>
          </div>
        ) : (
          <div className="p-4 sm:p-6">
            {weekTasks.length === 0 ? (
              <EmptyState icon={CalendarClock} title="No tasks this week" action={<Button onClick={() => setAiOpen(true)}>Generate a plan</Button>}>
                Generate an AI plan or add tasks manually.
              </EmptyState>
            ) : (
              <ol className="space-y-6">
                {days
                  .filter((d) => weekTasks.some((t) => t.date === d))
                  .map((d) => (
                    <li key={d}>
                      <p className={cn("mb-2 text-xs font-semibold uppercase tracking-wider", d === TODAY_ISO ? "text-primary" : "text-muted")}>
                        {d === TODAY_ISO ? "Today · " : ""}
                        {fmtDay(d, { weekday: "long", day: "numeric", month: "long" })}
                      </p>
                      <ul className="space-y-2 border-l-2 border-border pl-4">
                        {weekTasks
                          .filter((t) => t.date === d)
                          .sort((a, b) => a.start.localeCompare(b.start))
                          .map((t) => {
                            const Icon = SUBJECT_ICON[t.subject];
                            return (
                              <li key={t.id} className="flex items-center gap-3 rounded-xl border border-border bg-surface p-3">
                                <button type="button" onClick={() => store.toggleTask(t.id)} aria-pressed={t.done} aria-label={t.done ? `Mark ${t.title} as not done` : `Mark ${t.title} as done`}>
                                  {t.done ? <CheckCircle2 className="h-5 w-5 text-success" /> : <Circle className="h-5 w-5 text-border-strong hover:text-primary" />}
                                </button>
                                <span className={cn("hidden h-8 w-8 shrink-0 place-items-center rounded-lg sm:grid", SUBJECT_TONE[t.subject])}>
                                  <Icon className="h-4 w-4" />
                                </span>
                                <div className="min-w-0 flex-1">
                                  <p className={cn("truncate text-sm font-medium", t.done && "text-muted line-through")}>{t.title}</p>
                                  <p className="text-xs text-muted">
                                    {t.subject} · {t.chapter} · {t.priority} priority
                                  </p>
                                </div>
                                <Badge tone={KIND_TONE[t.kind]} className="hidden sm:inline-flex">
                                  {t.kind}
                                </Badge>
                                <span className="w-20 text-right text-xs text-muted tnum">
                                  {t.start} · {t.durationMin}m
                                </span>
                                {taskMenu(t)}
                              </li>
                            );
                          })}
                      </ul>
                    </li>
                  ))}
              </ol>
            )}
          </div>
        )}
      </Card>

      <TaskDialog draft={draft} setDraft={setDraft} onSave={saveDraft} />
      <ConfirmDialog
        open={!!deleting}
        onClose={() => setDeleting(null)}
        tone="danger"
        title="Delete this task?"
        description={deleting?.title}
        confirmLabel="Delete task"
        onConfirm={() => {
          if (!deleting) return;
          const t = deleting;
          store.removeTask(t.id);
          const { id: _id, ...rest } = t;
          void _id;
          toast({ title: "Task deleted", action: { label: "Undo", onClick: () => store.addTask(rest) } });
        }}
      />
      <AiPlanDialog open={aiOpen} onClose={() => setAiOpen(false)} />
    </>
  );
}

function TaskDialog({ draft, setDraft, onSave }: { draft: Draft | null; setDraft: (d: Draft | null) => void; onSave: () => void }) {
  const chapters = CHAPTERS.filter((c) => c.subject === draft?.subject);
  return (
    <Dialog
      open={!!draft}
      onClose={() => setDraft(null)}
      title={draft?.id ? "Edit or reschedule task" : "Add a study task"}
      description="Tasks appear on your calendar and count toward your daily goal."
      footer={
        <>
          <Button variant="secondary" onClick={() => setDraft(null)}>
            Cancel
          </Button>
          <Button onClick={onSave}>{draft?.id ? "Save changes" : "Add task"}</Button>
        </>
      }
    >
      {draft && (
        <form
          className="grid gap-4 sm:grid-cols-2"
          onSubmit={(e) => {
            e.preventDefault();
            onSave();
          }}
        >
          <div className="sm:col-span-2">
            <Field label="Title" htmlFor="task-title">
              <Input id="task-title" data-autofocus value={draft.title} onChange={(e) => setDraft({ ...draft, title: e.target.value })} placeholder="e.g. 25 MCQs on capacitors" />
            </Field>
          </div>
          <Field label="Subject" htmlFor="task-subject">
            <Select
              id="task-subject"
              value={draft.subject}
              onChange={(e) => {
                const subject = e.target.value as Subject;
                setDraft({ ...draft, subject, chapter: CHAPTERS.find((c) => c.subject === subject)?.name ?? "" });
              }}
            >
              {SUBJECTS.map((s) => (
                <option key={s}>{s}</option>
              ))}
            </Select>
          </Field>
          <Field label="Chapter" htmlFor="task-chapter">
            <Select id="task-chapter" value={draft.chapter} onChange={(e) => setDraft({ ...draft, chapter: e.target.value })}>
              {chapters.map((c) => (
                <option key={c.id}>{c.name}</option>
              ))}
            </Select>
          </Field>
          <Field label="Type" htmlFor="task-kind">
            <Select id="task-kind" value={draft.kind} onChange={(e) => setDraft({ ...draft, kind: e.target.value as TaskKind })}>
              {KINDS.map((k) => (
                <option key={k}>{k}</option>
              ))}
            </Select>
          </Field>
          <Field label="Priority" htmlFor="task-priority">
            <Select id="task-priority" value={draft.priority} onChange={(e) => setDraft({ ...draft, priority: e.target.value as StudyTask["priority"] })}>
              <option>High</option>
              <option>Medium</option>
              <option>Low</option>
            </Select>
          </Field>
          <Field label="Date" htmlFor="task-date">
            <Input id="task-date" type="date" value={draft.date} onChange={(e) => setDraft({ ...draft, date: e.target.value })} />
          </Field>
          <div className="grid grid-cols-2 gap-3">
            <Field label="Start" htmlFor="task-start">
              <Input id="task-start" type="time" value={draft.start} onChange={(e) => setDraft({ ...draft, start: e.target.value })} />
            </Field>
            <Field label="Minutes" htmlFor="task-min">
              <Input id="task-min" type="number" min={10} max={240} step={5} value={draft.durationMin} onChange={(e) => setDraft({ ...draft, durationMin: Number(e.target.value) })} />
            </Field>
          </div>
          <button type="submit" className="hidden" />
        </form>
      )}
    </Dialog>
  );
}

function AiPlanDialog({ open, onClose }: { open: boolean; onClose: () => void }) {
  const store = useStudentStore();
  const toast = useToast();
  const [hours, setHours] = useState(4);
  const [focus, setFocus] = useState<"weak" | "balanced" | "revision">("weak");
  const [includeMock, setIncludeMock] = useState(true);
  const [stage, setStage] = useState<"form" | "thinking" | "preview">("form");
  const [preview, setPreview] = useState<StudyTask[]>([]);

  function generate() {
    setStage("thinking");
    window.setTimeout(() => {
      const weak = WEAK_TOPICS.slice(0, focus === "balanced" ? 3 : 5);
      const out: StudyTask[] = [];
      for (let i = 0; i < 7; i++) {
        const date = isoDay(3 + i);
        const w = weak[i % weak.length];
        const kinds: TaskKind[] = focus === "revision" ? ["Revise", "Practice"] : ["Learn", "Practice", "Revise"];
        const perDay = Math.max(2, Math.min(4, Math.round(hours / 1.2)));
        for (let k = 0; k < perDay; k++) {
          const kind = includeMock && i === 6 && k === 0 ? "Mock test" : kinds[k % kinds.length];
          const subject = kind === "Mock test" ? "Physics" : (SUBJECTS[(i + k) % 3] as Subject);
          const chapter = k === 0 ? w.chapter : (CHAPTERS.find((c) => c.subject === subject && c.name !== w.chapter)?.name ?? w.chapter);
          out.push({
            id: `ai-${i}-${k}`,
            title: kind === "Mock test" ? "JEE Main Full Mock 09" : `${chapter}: ${kind === "Learn" ? "concept lesson" : kind === "Practice" ? "adaptive set" : "flashcards + error log"}`,
            subject: k === 0 && kind !== "Mock test" ? w.subject : subject,
            chapter: kind === "Mock test" ? "Full syllabus" : chapter,
            kind,
            date,
            start: ["07:00", "10:00", "16:00", "19:30"][k],
            durationMin: kind === "Mock test" ? 180 : kind === "Revise" ? 30 : Math.round((hours * 60) / perDay / 5) * 5,
            done: false,
            priority: k === 0 ? "High" : "Medium",
            ai: true,
          });
        }
      }
      setPreview(out);
      setStage("preview");
    }, 1400);
  }

  function close() {
    onClose();
    window.setTimeout(() => setStage("form"), 200);
  }

  function apply() {
    const keep = store.tasks.filter((t) => !(t.ai && !t.done && preview.some((p) => p.date === t.date)));
    store.replaceTasks([...keep, ...preview.map((p, i) => ({ ...p, id: `ai${Date.now()}${i}` }))]);
    toast({ title: "AI plan added", description: `${preview.length} tasks scheduled from ${fmtDay(preview[0].date)}.` });
    close();
  }

  return (
    <Dialog
      open={open}
      onClose={close}
      size="lg"
      title={
        <span className="flex items-center gap-2">
          <Sparkles className="h-4 w-4 text-primary" /> Generate next week&apos;s plan
        </span>
      }
      description="The AI uses your mastery, exam weightage and available hours."
      footer={
        stage === "preview" ? (
          <>
            <Button variant="secondary" onClick={() => setStage("form")}>
              Adjust
            </Button>
            <Button onClick={apply}>Add {preview.length} tasks to plan</Button>
          </>
        ) : (
          <>
            <Button variant="secondary" onClick={close}>
              Cancel
            </Button>
            <Button onClick={generate} loading={stage === "thinking"}>
              <Wand2 className="h-4 w-4" /> Generate plan
            </Button>
          </>
        )
      }
    >
      {stage === "form" && (
        <div className="space-y-5">
          <Field label={`Study hours per day: ${hours}h`} htmlFor="ai-hours">
            <input id="ai-hours" type="range" min={2} max={8} value={hours} onChange={(e) => setHours(Number(e.target.value))} className="w-full accent-[var(--primary)]" />
          </Field>
          <div>
            <p className="mb-2 text-sm font-medium">Focus</p>
            <SegmentedControl
              label="Plan focus"
              value={focus}
              onChange={setFocus}
              options={[
                { value: "weak", label: "Fix weak topics" },
                { value: "balanced", label: "Balanced" },
                { value: "revision", label: "Revision-heavy" },
              ]}
            />
          </div>
          <Checkbox checked={includeMock} onChange={setIncludeMock} label="End the week with a full-length mock test" />
        </div>
      )}
      {stage === "thinking" && (
        <div className="space-y-3 py-6" role="status">
          {["Reading your last 4 mocks and 2,735 answers", "Ranking chapters by marks lost × exam weightage", "Balancing subjects across 7 days"].map((t, i) => (
            <p key={t} className="fade-in flex items-center gap-2 text-sm text-muted" style={{ animationDelay: `${i * 300}ms` }}>
              <span className="h-1.5 w-1.5 animate-pulse rounded-full bg-primary" /> {t}…
            </p>
          ))}
        </div>
      )}
      {stage === "preview" && (
        <div className="space-y-4">
          <p className="rounded-xl bg-primary-soft p-3 text-sm">
            <strong>{preview.length} tasks</strong> over 7 days, ~{hours}h/day. High-priority slots go to{" "}
            {Array.from(new Set(preview.filter((p) => p.priority === "High" && p.kind !== "Mock test").map((p) => p.chapter)))
              .slice(0, 3)
              .join(", ")}
            .
          </p>
          <ul className="divide-y divide-border rounded-xl border border-border">
            {preview.slice(0, 9).map((p) => (
              <li key={p.id} className="flex items-center gap-3 px-3 py-2 text-sm">
                <span className="w-20 shrink-0 text-xs text-muted">{fmtDay(p.date, { weekday: "short", day: "numeric" })}</span>
                <span className="min-w-0 flex-1 truncate">{p.title}</span>
                <Badge tone={KIND_TONE[p.kind]}>{p.kind}</Badge>
              </li>
            ))}
          </ul>
          {preview.length > 9 && <p className="text-center text-xs text-muted">+ {preview.length - 9} more tasks</p>}
        </div>
      )}
    </Dialog>
  );
}
