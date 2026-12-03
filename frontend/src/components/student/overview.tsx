"use client";

import {
  ArrowRight,
  Atom,
  BookOpenCheck,
  Bookmark,
  Brain,
  CalendarDays,
  CheckCircle2,
  Circle,
  Clock,
  Flame,
  FlaskConical,
  PartyPopper,
  Repeat,
  Sigma,
  Sparkles,
  Target,
  Timer,
  TrendingUp,
  X,
} from "lucide-react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { useState } from "react";
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip as RTooltip, XAxis, YAxis } from "recharts";
import { axisProps, ChartFrame, ChartTooltip, gridProps, SERIES } from "@/components/charts/chart-kit";
import { Badge, Card, Delta, LinkButton, Progress, ProgressRing, SectionTitle, Tooltip, useToast } from "@/components/ui";
import { ACTIVITY, CONTINUE_LEARNING, MASTERY, MOCK_HISTORY, STUDENT_PROFILE, TODAY_ISO, WEAK_TOPICS, fmtDay } from "@/lib/mock/student";
import { useStudentStore } from "@/lib/mock/student-store";
import { useSession } from "@/lib/session";
import { cn } from "@/lib/utils";

export const SUBJECT_ICON = { Physics: Atom, Chemistry: FlaskConical, Mathematics: Sigma } as const;
export const SUBJECT_TONE = {
  Physics: "bg-[color-mix(in_oklab,var(--chart-1)_14%,transparent)] text-[var(--chart-1)]",
  Chemistry: "bg-[color-mix(in_oklab,var(--chart-2)_14%,transparent)] text-[var(--chart-2)]",
  Mathematics: "bg-[color-mix(in_oklab,var(--chart-3)_14%,transparent)] text-[var(--chart-3)]",
} as const;

function greeting() {
  const h = new Date().getHours();
  return h < 12 ? "Good morning" : h < 17 ? "Good afternoon" : "Good evening";
}

export function Overview() {
  const { user } = useSession();
  const store = useStudentStore();
  const params = useSearchParams();
  const toast = useToast();
  const [welcome, setWelcome] = useState(params.get("welcome") === "1");
  const first = user?.name.split(" ")[0] ?? "there";

  const today = store.tasks.filter((t) => t.date === TODAY_ISO).sort((a, b) => a.start.localeCompare(b.start));
  const doneToday = today.filter((t) => t.done).length;
  const goalPct = Math.round((STUDENT_PROFILE.todayMin / store.prefs.dailyGoalMin) * 100);
  const recent = MOCK_HISTORY.filter((m) => m.total === 300).slice(-5);
  const last = recent[recent.length - 1];
  const prev = recent[recent.length - 2];
  const daysLeft = Math.round((new Date(`${STUDENT_PROFILE.examDate}T00:00:00`).getTime() - new Date(`${TODAY_ISO}T00:00:00`).getTime()) / 86400000);
  const week = ["M", "T", "W", "T", "F", "S", "S"];

  return (
    <div className="space-y-6">
      {welcome && (
        <div className="fade-in flex items-start gap-4 rounded-2xl border border-primary/25 bg-primary-soft p-4 sm:items-center">
          <PartyPopper className="mt-0.5 h-5 w-5 shrink-0 text-primary sm:mt-0" />
          <div className="min-w-0 flex-1 text-sm">
            <p className="font-semibold">Your workspace is ready, {first}.</p>
            <p className="text-muted">We&apos;ve drafted a plan for {user?.targetExam}. Take the 15-minute diagnostic so the AI can personalise it.</p>
          </div>
          <LinkButton href="/dashboard/mock-tests" size="sm" className="hidden sm:inline-flex">
            Start diagnostic
          </LinkButton>
          <button type="button" className="rounded-md p-1 text-muted hover:text-foreground" onClick={() => setWelcome(false)} aria-label="Dismiss welcome message">
            <X className="h-4 w-4" />
          </button>
        </div>
      )}

      {/* Header */}
      <div className="flex flex-col gap-4 md:flex-row md:items-end md:justify-between">
        <div>
          <p className="text-sm text-muted">{fmtDay(TODAY_ISO, { weekday: "long", day: "numeric", month: "long" })}</p>
          <h1 className="mt-1 text-2xl font-semibold tracking-tight sm:text-[28px]">
            {greeting()}, {first}
          </h1>
          <p className="mt-1 text-sm text-muted">
            {today.length - doneToday > 0 ? `${today.length - doneToday} tasks left today — you're ${goalPct}% of the way to your daily goal.` : "Today's plan is complete. Great work!"}
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <span className="inline-flex h-10 items-center gap-2 rounded-lg border border-border bg-surface px-3 text-sm">
            <Target className="h-4 w-4 text-primary" />
            <span className="font-medium">{user?.targetExam ?? STUDENT_PROFILE.targetExam}</span>
            <span className="text-muted">· {daysLeft} days</span>
          </span>
          <LinkButton href="/dashboard/study-plan">
            <CalendarDays className="h-4 w-4" /> Open study plan
          </LinkButton>
        </div>
      </div>

      {/* KPI row */}
      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <Card className="flex items-center gap-4 p-4">
          <ProgressRing value={goalPct} size={84} stroke={8} label={`Daily goal ${goalPct}% complete`}>
            <span className="text-base font-semibold tnum">{goalPct}%</span>
          </ProgressRing>
          <div className="min-w-0">
            <p className="text-[13px] font-medium text-muted">Daily study goal</p>
            <p className="mt-0.5 text-lg font-semibold tnum">
              {Math.floor(STUDENT_PROFILE.todayMin / 60)}h {STUDENT_PROFILE.todayMin % 60}m
              <span className="text-sm font-normal text-muted"> / {store.prefs.dailyGoalMin / 60}h</span>
            </p>
            <p className="mt-0.5 text-xs text-muted tnum">
              {STUDENT_PROFILE.questionsToday} of {STUDENT_PROFILE.questionsGoal} questions
            </p>
          </div>
        </Card>
        <Card className="p-4">
          <div className="flex items-center justify-between">
            <p className="text-[13px] font-medium text-muted">Study streak</p>
            <Flame className="h-4 w-4 text-[#e8970c]" />
          </div>
          <p className="mt-1 text-2xl font-semibold tnum">
            {STUDENT_PROFILE.streak} <span className="text-sm font-normal text-muted">days</span>
          </p>
          <div className="mt-2.5 flex gap-1.5" aria-label="This week: studied Monday to Friday">
            {week.map((d, i) => (
              <div key={i} className="flex flex-1 flex-col items-center gap-1">
                <span className={cn("h-6 w-full rounded-md", i < 5 ? "bg-primary" : i === 5 ? "border border-dashed border-border-strong" : "bg-surface-muted")} />
                <span className="text-[10px] text-muted">{d}</span>
              </div>
            ))}
          </div>
        </Card>
        <Card className="p-4">
          <div className="flex items-center justify-between">
            <p className="text-[13px] font-medium text-muted">Last mock score</p>
            <Timer className="h-4 w-4 text-muted" />
          </div>
          <p className="mt-1 text-2xl font-semibold tnum">
            {last.score}
            <span className="text-sm font-normal text-muted">/300</span>
          </p>
          <div className="mt-1.5 flex items-center gap-2 text-xs text-muted">
            <Delta value={last.score - prev.score} suffix=" marks" /> vs previous mock
          </div>
          <p className="mt-1.5 text-xs text-muted">{last.percentile} percentile · {last.accuracy}% accuracy</p>
        </Card>
        <Card className="p-4">
          <div className="flex items-center justify-between">
            <p className="text-[13px] font-medium text-muted">Predicted percentile</p>
            <Tooltip content="Estimated from your last 4 mocks, weighted toward recent attempts.">
              <button type="button" className="rounded text-muted hover:text-foreground" aria-label="How is this calculated?">
                <TrendingUp className="h-4 w-4" />
              </button>
            </Tooltip>
          </div>
          <p className="mt-1 text-2xl font-semibold tnum">{STUDENT_PROFILE.predictedPercentile}</p>
          <Progress value={STUDENT_PROFILE.predictedPercentile} className="mt-3" label="Predicted percentile" />
          <p className="mt-2 text-xs text-muted">Target 98.0 · +1.6 needed in Mathematics</p>
        </Card>
      </div>

      {/* AI recommendation + today's tasks */}
      <div className="grid gap-4 xl:grid-cols-[1.25fr_1fr]">
        <div className="relative overflow-hidden rounded-2xl bg-navy-950 p-6 text-white shadow-card">
          <div className="absolute -right-16 -top-24 h-64 w-64 rounded-full bg-[#3559f5]/35 blur-3xl" aria-hidden />
          <div className="relative">
            <p className="flex items-center gap-2 text-xs font-semibold uppercase tracking-[0.14em] text-[#c9f65b]">
              <Sparkles className="h-3.5 w-3.5" /> What should I study next?
            </p>
            <h2 className="mt-3 text-xl font-semibold tracking-tight">Definite Integration — properties drill</h2>
            <p className="mt-2 max-w-xl text-sm leading-relaxed text-white/65">
              It&apos;s your lowest-mastery chapter (42%) and carries 2–3 questions per paper. Your last two sets missed King&apos;s property on symmetric
              limits. A 50-minute drill should lift accuracy to ~60% and is worth an estimated <strong className="text-white">+8 marks</strong> per mock.
            </p>
            <div className="mt-5 flex flex-wrap gap-2 text-xs">
              {["50 min", "25 questions", "Medium → Hard", "Mathematics"].map((t) => (
                <span key={t} className="rounded-full border border-white/10 bg-white/5 px-2.5 py-1 text-white/75">
                  {t}
                </span>
              ))}
            </div>
            <div className="mt-6 flex flex-wrap gap-2">
              <LinkButton href="/dashboard/practice?topic=Definite%20Integration&difficulty=Medium" variant="light">
                <Brain className="h-4 w-4" /> Start AI drill
              </LinkButton>
              <LinkButton href="/dashboard/weak-topics" variant="outline-dark">
                Why this topic?
              </LinkButton>
            </div>
          </div>
        </div>

        <Card>
          <SectionTitle
            title="Today's plan"
            description={`${doneToday} of ${today.length} done`}
            action={
              <Link href="/dashboard/study-plan" className="text-xs font-medium text-primary hover:underline">
                View week
              </Link>
            }
          />
          <Progress value={(doneToday / Math.max(today.length, 1)) * 100} className="mb-3" label="Today's tasks complete" />
          <ul className="space-y-1">
            {today.map((t) => {
              const Icon = SUBJECT_ICON[t.subject];
              return (
                <li key={t.id}>
                  <button
                    type="button"
                    onClick={() => {
                      store.toggleTask(t.id);
                      if (!t.done) toast({ title: "Task completed", description: t.title, action: { label: "Undo", onClick: () => store.toggleTask(t.id) } });
                    }}
                    aria-pressed={t.done}
                    className="group flex w-full items-center gap-3 rounded-lg px-2 py-2 text-left hover:bg-surface-muted"
                  >
                    {t.done ? <CheckCircle2 className="h-5 w-5 shrink-0 text-success" /> : <Circle className="h-5 w-5 shrink-0 text-border-strong group-hover:text-primary" />}
                    <span className="min-w-0 flex-1">
                      <span className={cn("block truncate text-sm font-medium", t.done && "text-muted line-through")}>{t.title}</span>
                      <span className="flex items-center gap-1.5 text-xs text-muted">
                        <Icon className="h-3 w-3" /> {t.subject} · {t.kind} · {t.durationMin} min
                      </span>
                    </span>
                    <span className="text-xs text-muted tnum">{t.start}</span>
                  </button>
                </li>
              );
            })}
          </ul>
        </Card>
      </div>

      {/* Mock performance + mastery */}
      <div className="grid gap-4 xl:grid-cols-[1.25fr_1fr]">
        <Card>
          <SectionTitle
            title="Recent mock performance"
            description="Score by subject, last 5 full mocks (out of 100 each)"
            action={
              <LinkButton href="/dashboard/analytics" variant="ghost" size="sm">
                Analytics <ArrowRight className="h-3.5 w-3.5" />
              </LinkButton>
            }
          />
          <ChartFrame summary={`Subject scores across the last five mocks. Latest: Physics ${last.physics}, Chemistry ${last.chemistry}, Mathematics ${last.maths}.`} height={240}>
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={recent.map((m) => ({ name: m.name.replace("JEE Main Full ", ""), Physics: m.physics, Chemistry: m.chemistry, Mathematics: m.maths }))} barGap={2} barCategoryGap="24%">
                <CartesianGrid {...gridProps} />
                <XAxis dataKey="name" {...axisProps} />
                <YAxis {...axisProps} width={28} domain={[0, 100]} />
                <RTooltip cursor={{ fill: "var(--surface-muted)" }} content={<ChartTooltip />} />
                <Bar dataKey="Physics" fill={SERIES.Physics} radius={[4, 4, 0, 0]} maxBarSize={18} />
                <Bar dataKey="Chemistry" fill={SERIES.Chemistry} radius={[4, 4, 0, 0]} maxBarSize={18} />
                <Bar dataKey="Mathematics" fill={SERIES.Mathematics} radius={[4, 4, 0, 0]} maxBarSize={18} />
              </BarChart>
            </ResponsiveContainer>
          </ChartFrame>
          <div className="mt-3 grid grid-cols-3 gap-2 border-t border-border pt-3">
            {(["Physics", "Chemistry", "Mathematics"] as const).map((s) => {
              const key = s === "Mathematics" ? "maths" : (s.toLowerCase() as "physics" | "chemistry");
              return (
                <div key={s}>
                  <p className="flex items-center gap-1.5 text-xs text-muted">
                    <span className="h-2 w-2 rounded-full" style={{ background: SERIES[s] }} /> {s}
                  </p>
                  <p className="mt-0.5 text-sm font-semibold tnum">
                    {last[key]} <span className="text-xs font-normal text-muted">({last[key] - prev[key] >= 0 ? "+" : ""}{last[key] - prev[key]})</span>
                  </p>
                </div>
              );
            })}
          </div>
        </Card>

        <Card>
          <SectionTitle
            title="Topic mastery"
            description="Weakest chapters first"
            action={
              <Link href="/dashboard/weak-topics" className="text-xs font-medium text-primary hover:underline">
                All weak topics
              </Link>
            }
          />
          <ul className="space-y-3.5">
            {WEAK_TOPICS.slice(0, 4)
              .concat(MASTERY.filter((m) => m.mastery >= 85).slice(0, 1))
              .map((m) => (
                <li key={m.chapter}>
                  <div className="flex items-center justify-between gap-2 text-sm">
                    <span className="min-w-0 truncate font-medium">{m.chapter}</span>
                    <span className="flex shrink-0 items-center gap-2">
                      {m.mastery < 60 ? <Badge tone="danger">Weak</Badge> : <Badge tone="success">Strong</Badge>}
                      <span className="w-9 text-right text-xs font-semibold tnum">{m.mastery}%</span>
                    </span>
                  </div>
                  <div className="mt-1.5 flex items-center gap-2">
                    <Progress value={m.mastery} tone={m.mastery < 50 ? "danger" : m.mastery < 60 ? "warning" : "success"} label={`${m.chapter} mastery`} />
                  </div>
                  <p className="mt-1 text-[11px] text-muted">
                    {m.subject} · {m.attempted} attempted · {m.trend >= 0 ? "▲" : "▼"} {Math.abs(m.trend)}% this week
                  </p>
                </li>
              ))}
          </ul>
        </Card>
      </div>

      {/* Continue learning */}
      <section aria-labelledby="continue-heading">
        <div className="mb-3 flex items-center justify-between">
          <h2 id="continue-heading" className="text-[15px] font-semibold">
            Continue learning
          </h2>
          <Link href="/dashboard/practice" className="text-xs font-medium text-primary hover:underline">
            Open AI practice
          </Link>
        </div>
        <div className="grid gap-4 md:grid-cols-3">
          {CONTINUE_LEARNING.map((c) => {
            const Icon = SUBJECT_ICON[c.subject as keyof typeof SUBJECT_ICON];
            return (
              <Link key={c.id} href={c.href} className="group rounded-2xl border border-border bg-surface p-4 shadow-card transition-[border-color,transform] hover:-translate-y-0.5 hover:border-primary/40">
                <div className="flex items-start justify-between">
                  <span className={cn("grid h-9 w-9 place-items-center rounded-lg", SUBJECT_TONE[c.subject as keyof typeof SUBJECT_TONE])}>
                    <Icon className="h-[18px] w-[18px]" />
                  </span>
                  <ArrowRight className="h-4 w-4 text-muted transition-transform group-hover:translate-x-0.5 group-hover:text-primary" />
                </div>
                <p className="mt-3 font-semibold">{c.title}</p>
                <p className="mt-0.5 text-xs text-muted">{c.subtitle}</p>
                <Progress value={c.progress} className="mt-3" label={`${c.title} progress`} />
              </Link>
            );
          })}
        </div>
      </section>

      {/* Activity + notifications */}
      <div className="grid gap-4 lg:grid-cols-2">
        <Card>
          <SectionTitle title="Activity" description="Today and yesterday" />
          <ol className="relative space-y-5 before:absolute before:bottom-2 before:left-[15px] before:top-2 before:w-px before:bg-border">
            {ACTIVITY.map((a) => {
              const Icon = { learn: BookOpenCheck, practice: Target, ai: Sparkles, revise: Repeat, bookmark: Bookmark }[a.kind];
              return (
                <li key={a.id} className="relative flex gap-3">
                  <span className="relative z-10 grid h-8 w-8 shrink-0 place-items-center rounded-full border border-border bg-surface text-muted">
                    <Icon className="h-3.5 w-3.5" />
                  </span>
                  <div className="min-w-0 flex-1 pt-1">
                    <p className="text-sm font-medium">{a.title}</p>
                    <p className="text-xs text-muted">{a.detail}</p>
                  </div>
                  <span className="pt-1 text-xs text-muted tnum">{a.time}</span>
                </li>
              );
            })}
          </ol>
        </Card>
        <Card>
          <SectionTitle
            title="Notifications"
            description={`${store.notifications.filter((n) => !n.read).length} unread`}
            action={
              <Link href="/dashboard/notifications" className="text-xs font-medium text-primary hover:underline">
                View all
              </Link>
            }
          />
          <ul className="divide-y divide-border">
            {store.notifications.slice(0, 4).map((n) => (
              <li key={n.id} className="flex gap-3 py-3 first:pt-0 last:pb-0">
                <span className={cn("mt-1.5 h-2 w-2 shrink-0 rounded-full", n.read ? "bg-border" : "bg-primary")} aria-hidden />
                <div className="min-w-0 flex-1">
                  <p className={cn("text-sm", !n.read && "font-medium")}>{n.title}</p>
                  <p className="line-clamp-1 text-xs text-muted">{n.body}</p>
                </div>
                <span className="flex shrink-0 items-center gap-1 text-[11px] text-muted">
                  <Clock className="h-3 w-3" /> {n.time}
                </span>
              </li>
            ))}
          </ul>
        </Card>
      </div>
    </div>
  );
}
