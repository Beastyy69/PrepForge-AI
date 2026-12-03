"use client";

import { AlertTriangle, Brain, CalendarPlus, CheckCircle2, Crosshair, TrendingDown, TrendingUp } from "lucide-react";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { Badge, Button, Card, EmptyState, LinkButton, PageHeader, Progress, ProgressRing, SectionTitle, SegmentedControl, useToast } from "@/components/ui";
import { isoDay, MASTERY, WEAK_TOPIC_DETAIL, WEAK_TOPICS, fmtDay } from "@/lib/mock/student";
import { useStudentStore } from "@/lib/mock/student-store";
import { cn } from "@/lib/utils";
import { SUBJECT_ICON, SUBJECT_TONE } from "./overview";

export function WeakTopics() {
  const store = useStudentStore();
  const toast = useToast();
  const router = useRouter();
  const [subject, setSubject] = useState<"All" | "Physics" | "Chemistry" | "Mathematics">("All");
  const list = WEAK_TOPICS.filter((w) => subject === "All" || w.subject === subject);
  const [selected, setSelected] = useState(list[0]?.chapter ?? "");
  const current = MASTERY.find((m) => m.chapter === selected) ?? list[0];
  const detail = current ? WEAK_TOPIC_DETAIL[current.chapter] : undefined;
  const marksLost = (m: (typeof MASTERY)[number]) => Math.round((100 - m.mastery) / 9);

  function schedule() {
    if (!current) return;
    store.addTask({
      title: `${current.chapter}: targeted drill (weak-topic plan)`,
      subject: current.subject,
      chapter: current.chapter,
      kind: "Practice",
      date: isoDay(1),
      start: "18:00",
      durationMin: 45,
      done: false,
      priority: "High",
      ai: true,
    });
    toast({ title: "Drill scheduled", description: `${current.chapter} · ${fmtDay(isoDay(1))} at 18:00`, action: { label: "View plan", onClick: () => router.push("/dashboard/study-plan") } });
  }

  return (
    <>
      <PageHeader
        eyebrow="Weak topics"
        title="The chapters costing you the most marks"
        description="Ranked by marks lost per mock × how quickly you can improve them. Fix the top three first."
        actions={
          <SegmentedControl
            label="Filter by subject"
            value={subject}
            onChange={(v) => {
              setSubject(v);
              const first = WEAK_TOPICS.find((w) => v === "All" || w.subject === v);
              if (first) setSelected(first.chapter);
            }}
            options={(["All", "Physics", "Chemistry", "Mathematics"] as const).map((v) => ({ value: v, label: v }))}
          />
        }
      />
      {list.length === 0 ? (
        <EmptyState icon={CheckCircle2} title={`No weak chapters in ${subject}`}>
          Every {subject} chapter is above 60% mastery. Keep it warm with revision.
        </EmptyState>
      ) : (
        <div className="grid gap-4 xl:grid-cols-[380px_1fr]">
          <Card className="p-2">
            <ul role="listbox" aria-label="Weak chapters">
              {list.map((w, i) => {
                const Icon = SUBJECT_ICON[w.subject];
                const on = w.chapter === current?.chapter;
                return (
                  <li key={w.chapter} role="option" aria-selected={on}>
                    <button type="button" onClick={() => setSelected(w.chapter)} className={cn("flex w-full items-center gap-3 rounded-xl p-3 text-left transition-colors", on ? "bg-primary-soft" : "hover:bg-surface-muted")}>
                      <span className="w-5 text-center text-xs font-semibold text-muted tnum">{i + 1}</span>
                      <span className={cn("grid h-9 w-9 shrink-0 place-items-center rounded-lg", SUBJECT_TONE[w.subject])}>
                        <Icon className="h-4 w-4" />
                      </span>
                      <span className="min-w-0 flex-1">
                        <span className="block truncate text-sm font-medium">{w.chapter}</span>
                        <span className="block text-xs text-muted">
                          ~{marksLost(w)} marks lost / mock · {w.trend >= 0 ? "improving" : "slipping"}
                        </span>
                      </span>
                      <span className={cn("text-sm font-semibold tnum", w.mastery < 50 ? "text-danger" : "text-warning")}>{w.mastery}%</span>
                    </button>
                  </li>
                );
              })}
            </ul>
          </Card>

          {current && (
            <div className="space-y-4">
              <Card>
                <div className="flex flex-col gap-5 sm:flex-row sm:items-center">
                  <ProgressRing value={current.mastery} size={112} stroke={10} barClassName={current.mastery < 50 ? "stroke-danger" : "stroke-warning"} label={`${current.chapter} mastery ${current.mastery}%`}>
                    <div>
                      <p className="text-2xl font-semibold tnum">{current.mastery}%</p>
                      <p className="text-[11px] text-muted">mastery</p>
                    </div>
                  </ProgressRing>
                  <div className="min-w-0 flex-1">
                    <div className="flex flex-wrap items-center gap-2">
                      <h2 className="text-xl font-semibold tracking-tight">{current.chapter}</h2>
                      <Badge>{current.subject}</Badge>
                    </div>
                    <p className="mt-1 text-sm text-muted">{detail?.examWeight ?? "Regularly tested"} · last practised {fmtDay(current.lastPracticed)}</p>
                    <div className="mt-3 grid grid-cols-3 gap-3 text-sm">
                      <div>
                        <p className="text-xs text-muted">Accuracy</p>
                        <p className="font-semibold tnum">{current.accuracy}%</p>
                      </div>
                      <div>
                        <p className="text-xs text-muted">Avg time</p>
                        <p className="font-semibold tnum">{current.avgTimeSec}s</p>
                      </div>
                      <div>
                        <p className="text-xs text-muted">This week</p>
                        <p className={cn("flex items-center gap-1 font-semibold tnum", current.trend >= 0 ? "text-success" : "text-danger")}>
                          {current.trend >= 0 ? <TrendingUp className="h-3.5 w-3.5" /> : <TrendingDown className="h-3.5 w-3.5" />}
                          {current.trend >= 0 ? "+" : ""}
                          {current.trend}%
                        </p>
                      </div>
                    </div>
                  </div>
                </div>
                <div className="mt-5 flex flex-wrap gap-2 border-t border-border pt-5">
                  <LinkButton href={`/dashboard/practice?topic=${encodeURIComponent(current.chapter)}&difficulty=Medium`}>
                    <Brain className="h-4 w-4" /> Practise with AI now
                  </LinkButton>
                  <Button variant="secondary" onClick={schedule}>
                    <CalendarPlus className="h-4 w-4" /> Schedule a drill tomorrow
                  </Button>
                </div>
              </Card>

              <div className="grid gap-4 lg:grid-cols-2">
                <Card>
                  <SectionTitle title="Sub-topic accuracy" />
                  <ul className="space-y-4">
                    {(detail?.subtopics ?? []).map((s) => (
                      <li key={s.name}>
                        <div className="flex justify-between text-sm">
                          <span>{s.name}</span>
                          <span className="font-semibold tnum">{s.accuracy}%</span>
                        </div>
                        <Progress value={s.accuracy} tone={s.accuracy < 50 ? "danger" : s.accuracy < 65 ? "warning" : "success"} className="mt-1.5" label={`${s.name} accuracy`} />
                      </li>
                    ))}
                  </ul>
                </Card>
                <Card>
                  <SectionTitle title="Your recurring mistakes" description="Detected from your wrong answers" />
                  <ul className="space-y-3">
                    {(detail?.mistakes ?? ["Not enough data yet"]).map((m) => (
                      <li key={m} className="flex gap-2.5 text-sm">
                        <AlertTriangle className="mt-0.5 h-4 w-4 shrink-0 text-warning" />
                        {m}
                      </li>
                    ))}
                  </ul>
                </Card>
              </div>
              <Card className="bg-gradient-to-br from-primary-soft to-surface">
                <p className="flex items-center gap-2 text-sm font-semibold">
                  <Crosshair className="h-4 w-4 text-primary" /> 7-day recovery plan
                </p>
                <ol className="mt-3 grid gap-2 sm:grid-cols-3">
                  {["Day 1–2: concept refresh + 15 easy questions", "Day 3–5: 25 medium questions, review every mistake", "Day 6–7: timed hard set + flashcards"].map((s) => (
                    <li key={s} className="rounded-xl border border-border bg-surface p-3 text-sm">
                      {s}
                    </li>
                  ))}
                </ol>
              </Card>
            </div>
          )}
        </div>
      )}
    </>
  );
}
