"use client";

import { BookOpen, Code2, MessagesSquare, Target, TrendingDown, Timer } from "lucide-react";
import Link from "next/link";
import { useState } from "react";
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Line,
  LineChart,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { Alert, Button, Card, CardTitle, EmptyState, LinkButton, LoadState, PageHeader, Skeleton } from "@/components/ui";
import { api } from "@/lib/api";
import { useApi } from "@/lib/use-api";
import { CATEGORY_LABELS, cn, label } from "@/lib/utils";

type Accuracy = { answered: number; correct: number; accuracy: number | null };
type Overview = {
  objective_assessments: {
    label: string;
    attempts: number;
    average_percentage: number | null;
    history: { id: number; title: string; date: string; percentage: number | null }[];
    category_accuracy: ({ category: string } & Accuracy)[];
    topic_accuracy: ({ topic: string; category: string; avg_time_seconds: number | null } & Accuracy)[];
    weak_topics: { topic: string; accuracy: number }[];
    weak_topic_rule: string;
  };
  practice: {
    label: string;
    answered: number;
    correct: number;
    accuracy: number | null;
    by_source: ({ context: string } & Accuracy)[];
    category_accuracy: ({ category: string } & Accuracy)[];
    topic_accuracy: ({ topic: string; category: string } & Accuracy)[];
  };
  ai_practice_feedback: {
    label: string;
    completed_interviews: number;
    trend: { id: number; date: string; interview_type: string; overall_practice_score: number | null }[];
    dimension_averages: Record<string, number>;
  };
  coding: { submissions: number; problems_solved: number };
};

type Tab = "tests" | "practice" | "interviews";

// Chart styling: recessive grid/axes, theme tokens only, tooltip on every chart.
const axis = { tick: { fontSize: 12, fill: "var(--muted)" }, stroke: "var(--border)" };
const tooltipStyle = {
  contentStyle: { background: "var(--surface)", border: "1px solid var(--border)", borderRadius: 8, fontSize: 12, color: "var(--foreground)" },
  cursor: { stroke: "var(--border)", fill: "var(--surface-muted)" },
};
const SOURCE_NAMES: Record<string, string> = { bank: "Question bank", practice: "Company topic practice" };
const shortDate = (d: string) => new Date(d).toLocaleDateString(undefined, { day: "numeric", month: "short" });

/** Accuracy -> semantic colour: green from 75%, amber from 60%, red below (60% = the weak-topic line). */
function tone(accuracy: number | null) {
  if (accuracy == null) return { bar: "var(--border)", text: "text-muted", soft: "bg-surface-muted" };
  if (accuracy >= 75) return { bar: "var(--success)", text: "text-success", soft: "bg-success-soft" };
  if (accuracy >= 60) return { bar: "var(--warning)", text: "text-warning", soft: "bg-warning-soft" };
  return { bar: "var(--danger)", text: "text-danger", soft: "bg-danger-soft" };
}

export default function AnalyticsPage() {
  const { data, loading, error, reload } = useApi(() => api<Overview>("/analytics/overview"));
  const [tables, setTables] = useState(false);
  const [tab, setTab] = useState<Tab>("tests");

  if (!data) {
    if (!loading) return <LoadState loading={false} error={error} onRetry={reload} />;
    return (
      <div aria-busy="true" aria-label="Loading analytics">
        <PageHeader title="Analytics" description="Your progress over time." />
        <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
          {[0, 1, 2, 3].map((i) => <Skeleton key={i} className="h-24 rounded-xl" />)}
        </div>
        <Skeleton className="mt-6 h-10 w-80" />
        <div className="mt-4 grid gap-4 lg:grid-cols-2">
          <Skeleton className="h-72 rounded-xl" />
          <Skeleton className="h-72 rounded-xl" />
        </div>
      </div>
    );
  }

  const o = data.objective_assessments;
  const p = data.practice;
  const ai = data.ai_practice_feedback;

  const tabs: { id: Tab; label: string; count: number }[] = [
    { id: "tests", label: "Timed tests", count: o.attempts },
    { id: "practice", label: "Practice", count: p.answered },
    { id: "interviews", label: "Interviews", count: ai.completed_interviews },
  ];

  return (
    <>
      <PageHeader
        title="Analytics"
        description="Your progress over time. Timed test scores, practice answers and interview feedback are kept apart."
        actions={
          <Button variant="secondary" size="sm" onClick={() => setTables(!tables)} aria-pressed={tables}>
            {tables ? "Show charts" : "Show as tables"}
          </Button>
        }
      />

      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        <Kpi icon={Timer} label="Timed tests" value={o.attempts}
          detail={o.average_percentage != null ? `${o.average_percentage}% average score` : "No tests finished yet"}
          accuracy={o.average_percentage} />
        <Kpi icon={BookOpen} label="Practice answers" value={p.answered}
          detail={p.accuracy != null ? `${p.accuracy}% correct` : "Bank and topic practice"}
          accuracy={p.accuracy} />
        <Kpi icon={Code2} label="Coding solved" value={data.coding.problems_solved}
          detail={`${data.coding.submissions} submission${data.coding.submissions === 1 ? "" : "s"}`} />
        <Kpi icon={MessagesSquare} label="Interviews" value={ai.completed_interviews}
          detail={Object.keys(ai.dimension_averages).length ? "With rubric feedback" : "None completed yet"} />
      </div>

      {o.weak_topics.length > 0 && (
        <Alert tone="warning" title="Topics to work on" className="fade-in mt-4">
          <div className="mt-1 flex flex-wrap items-center gap-2">
            {o.weak_topics.slice(0, 6).map((t) => (
              <LinkButton key={t.topic} href={`/questions?topic=${encodeURIComponent(t.topic)}`} variant="secondary" size="sm" className="h-7 rounded-full px-2.5 text-xs">
                <TrendingDown className="h-3.5 w-3.5 text-danger" aria-hidden /> {t.topic} · {t.accuracy}%
              </LinkButton>
            ))}
          </div>
          <p className="mt-2 text-xs">{o.weak_topic_rule} Click a topic to practise it in the question bank.</p>
        </Alert>
      )}

      <div role="tablist" aria-label="Analytics sections" className="mt-6 inline-flex max-w-full gap-1 overflow-x-auto rounded-lg border border-border bg-surface p-1">
        {tabs.map((t) => (
          <button
            key={t.id}
            role="tab"
            type="button"
            id={`tab-${t.id}`}
            aria-selected={tab === t.id}
            aria-controls={`panel-${t.id}`}
            onClick={() => setTab(t.id)}
            className={cn(
              "flex shrink-0 items-center gap-2 rounded-md px-3 py-1.5 text-sm font-medium transition-colors duration-150",
              tab === t.id ? "bg-primary text-primary-foreground shadow-sm" : "text-muted hover:bg-surface-muted hover:text-foreground",
            )}
          >
            {t.label}
            <span className={cn("rounded-full px-1.5 text-xs tabular-nums", tab === t.id ? "bg-primary-foreground/20" : "bg-surface-muted")}>{t.count}</span>
          </button>
        ))}
      </div>

      <div role="tabpanel" id={`panel-${tab}`} aria-labelledby={`tab-${tab}`} key={tab} className="fade-in mt-4">
        {tab === "tests" && <TestsPanel o={o} tables={tables} />}
        {tab === "practice" && <PracticePanel p={p} tables={tables} />}
        {tab === "interviews" && <InterviewsPanel ai={ai} tables={tables} />}
      </div>

      <p className="mt-8 text-xs text-muted">Camera observations are never included in analytics or scores.</p>
    </>
  );
}

function Kpi({ icon: Icon, label: name, value, detail, accuracy }: {
  icon: React.ComponentType<{ className?: string }>;
  label: string;
  value: number;
  detail: string;
  accuracy?: number | null;
}) {
  const t = tone(accuracy ?? null);
  return (
    <Card className="flex items-start gap-3 p-4">
      <span className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-primary-soft text-primary">
        <Icon className="h-4.5 w-4.5" aria-hidden />
      </span>
      <div className="min-w-0">
        <p className="text-xs font-medium uppercase tracking-wide text-muted">{name}</p>
        <p className="mt-0.5 text-2xl font-semibold tabular-nums">{value}</p>
        <p className={cn("mt-0.5 truncate text-xs", accuracy != null ? t.text : "text-muted")}>{detail}</p>
      </div>
    </Card>
  );
}

/** Horizontal accuracy meter for table rows. */
function Meter({ value }: { value: number | null }) {
  const t = tone(value);
  return (
    <div className="flex items-center gap-2">
      <div className="h-1.5 w-20 overflow-hidden rounded-full bg-surface-muted" aria-hidden>
        <div className="h-full rounded-full transition-[width] duration-500" style={{ width: `${value ?? 0}%`, background: t.bar }} />
      </div>
      <span className={cn("w-12 text-right text-xs font-medium tabular-nums", t.text)}>{value != null ? `${value}%` : "-"}</span>
    </div>
  );
}

function AccuracyBars({ rows, tables }: { rows: ({ name: string } & Accuracy)[]; tables: boolean }) {
  const data = rows.filter((r) => r.accuracy != null);
  if (tables) return <SimpleTable head={["Section", "Correct", "Accuracy"]} rows={data.map((c) => [c.name, `${c.correct}/${c.answered}`, `${c.accuracy}%`])} />;
  return (
    <div className="mt-3" style={{ height: Math.max(160, data.length * 34 + 30) }}>
      <ResponsiveContainer>
        <BarChart data={data} layout="vertical" margin={{ top: 4, right: 16, left: 8, bottom: 0 }} barCategoryGap={8}>
          <CartesianGrid stroke="var(--border)" strokeDasharray="3 3" horizontal={false} />
          <XAxis type="number" domain={[0, 100]} ticks={[0, 25, 50, 75, 100]} {...axis} />
          <YAxis type="category" dataKey="name" width={150} {...axis} />
          <ReferenceLine x={60} stroke="var(--danger)" strokeDasharray="4 4" strokeOpacity={0.6} />
          <Tooltip {...tooltipStyle} formatter={(v, _n, item) => [`${v}% (${item.payload.correct}/${item.payload.answered})`, "Accuracy"]} />
          <Bar isAnimationActive={false} dataKey="accuracy" radius={[0, 4, 4, 0]} maxBarSize={18}>
            {data.map((d) => <Cell key={d.name} fill={tone(d.accuracy).bar} />)}
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}

function TestsPanel({ o, tables }: { o: Overview["objective_assessments"]; tables: boolean }) {
  if (o.attempts === 0)
    return (
      <EmptyState title="No completed tests yet">
        <p>Finish a timed test to see your score trend and accuracy by section.</p>
        <LinkButton href="/assessments" size="sm" className="mt-3">Take a test</LinkButton>
      </EmptyState>
    );
  const history = o.history.map((h) => ({ ...h, label: shortDate(h.date) }));
  const categories = o.category_accuracy.map((c) => ({ ...c, name: label(CATEGORY_LABELS, c.category) }));
  const topics = [...o.topic_accuracy].sort((a, b) => (a.accuracy ?? 101) - (b.accuracy ?? 101));
  return (
    <>
      <p className="mb-3 text-sm text-muted">{o.label}</p>
      <div className="grid gap-4 lg:grid-cols-2">
        <Card>
          <CardTitle>Score per test</CardTitle>
          {tables ? (
            <SimpleTable head={["Test", "Date", "Score"]} rows={history.map((h) => [h.title, h.label, h.percentage != null ? `${h.percentage}%` : "-"])} />
          ) : (
            <div className="mt-3 h-60">
              <ResponsiveContainer>
                <AreaChart data={history} margin={{ top: 8, right: 12, left: -12, bottom: 0 }}>
                  <defs>
                    <linearGradient id="scoreFill" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="0%" stopColor="var(--primary)" stopOpacity={0.25} />
                      <stop offset="100%" stopColor="var(--primary)" stopOpacity={0} />
                    </linearGradient>
                  </defs>
                  <CartesianGrid stroke="var(--border)" strokeDasharray="3 3" vertical={false} />
                  <XAxis dataKey="label" {...axis} />
                  <YAxis domain={[0, 100]} ticks={[0, 25, 50, 75, 100]} {...axis} />
                  {o.average_percentage != null && (
                    <ReferenceLine y={o.average_percentage} stroke="var(--muted)" strokeDasharray="4 4"
                      label={{ value: `avg ${o.average_percentage}%`, position: "insideTopRight", fill: "var(--muted)", fontSize: 11 }} />
                  )}
                  <Tooltip {...tooltipStyle} formatter={(v) => [`${v}%`, "Score"]} labelFormatter={(_, pl) => pl?.[0]?.payload?.title ?? ""} />
                  <Area isAnimationActive={false} type="monotone" dataKey="percentage" stroke="var(--primary)" strokeWidth={2} fill="url(#scoreFill)"
                    dot={{ r: 3.5, strokeWidth: 2, fill: "var(--surface)" }} activeDot={{ r: 5 }} />
                </AreaChart>
              </ResponsiveContainer>
            </div>
          )}
        </Card>
        <Card>
          <CardTitle>Accuracy by section</CardTitle>
          <p className="text-xs text-muted">Dashed line = 60%, below it a topic counts as weak.</p>
          <AccuracyBars rows={categories} tables={tables} />
        </Card>
      </div>
      <TopicTable
        title="Topics, weakest first"
        rows={topics.map((t) => ({ ...t, extra: t.avg_time_seconds != null ? `${t.avg_time_seconds}s` : "-" }))}
        extraHead="Avg time"
      />
    </>
  );
}

function PracticePanel({ p, tables }: { p: Overview["practice"]; tables: boolean }) {
  if (p.answered === 0)
    return (
      <EmptyState title="No practice answers yet">
        <p>Check an answer in the question bank or in a company&apos;s topic practice. It shows up here.</p>
        <LinkButton href="/questions" size="sm" className="mt-3">Open the question bank</LinkButton>
      </EmptyState>
    );
  const categories = p.category_accuracy.map((c) => ({ ...c, name: label(CATEGORY_LABELS, c.category) }));
  const topics = [...p.topic_accuracy].sort((a, b) => (a.accuracy ?? 101) - (b.accuracy ?? 101));
  return (
    <>
      <p className="mb-3 text-sm text-muted">{p.label}</p>
      <div className="grid gap-4 lg:grid-cols-3">
        <Card className="lg:col-span-1">
          <CardTitle>Where you practised</CardTitle>
          <ul className="mt-3 space-y-3">
            {p.by_source.map((s) => (
              <li key={s.context} className="space-y-1.5">
                <div className="flex items-baseline justify-between gap-2 text-sm">
                  <span className="font-medium">{SOURCE_NAMES[s.context] ?? s.context}</span>
                  <span className="text-xs tabular-nums text-muted">{s.correct}/{s.answered} correct</span>
                </div>
                <Meter value={s.accuracy} />
              </li>
            ))}
          </ul>
          <div className="mt-4 flex items-center gap-2 rounded-lg bg-surface-muted p-3 text-sm">
            <Target className="h-4 w-4 shrink-0 text-primary" aria-hidden />
            <span>Overall <b className={tone(p.accuracy).text}>{p.accuracy ?? "-"}%</b> across {p.answered} answers</span>
          </div>
        </Card>
        <Card className="lg:col-span-2">
          <CardTitle>Accuracy by section</CardTitle>
          <p className="text-xs text-muted">Dashed line = 60%.</p>
          <AccuracyBars rows={categories} tables={tables} />
        </Card>
      </div>
      <TopicTable title="Practice topics, weakest first" rows={topics} />
    </>
  );
}

function InterviewsPanel({ ai, tables }: { ai: Overview["ai_practice_feedback"]; tables: boolean }) {
  const trend = ai.trend.filter((t) => t.overall_practice_score != null).map((t) => ({ ...t, label: shortDate(t.date) }));
  const dims = Object.entries(ai.dimension_averages);
  return (
    <>
      <Alert tone="info" className="mb-4">{ai.label}</Alert>
      {trend.length === 0 ? (
        <EmptyState title="No completed interviews yet">
          <p>Finish a mock interview to see your rubric scores here.</p>
          <LinkButton href="/interviews" size="sm" className="mt-3">Start an interview</LinkButton>
        </EmptyState>
      ) : (
        <div className="grid gap-4 lg:grid-cols-2">
          <Card>
            <CardTitle>Practice score per interview (1-5)</CardTitle>
            {tables ? (
              <SimpleTable head={["Date", "Type", "Score"]} rows={trend.map((t) => [t.label, t.interview_type, String(t.overall_practice_score)])} />
            ) : (
              <div className="mt-3 h-60">
                <ResponsiveContainer>
                  <LineChart data={trend} margin={{ top: 8, right: 12, left: -20, bottom: 0 }}>
                    <CartesianGrid stroke="var(--border)" strokeDasharray="3 3" vertical={false} />
                    <XAxis dataKey="label" {...axis} />
                    <YAxis domain={[1, 5]} ticks={[1, 2, 3, 4, 5]} {...axis} />
                    <Tooltip {...tooltipStyle} formatter={(v) => [v, "Practice score"]} labelFormatter={(_, pl) => pl?.[0]?.payload?.interview_type ?? ""} />
                    <Line isAnimationActive={false} dataKey="overall_practice_score" stroke="var(--primary)" strokeWidth={2} dot={{ r: 3.5, strokeWidth: 2, fill: "var(--surface)" }} />
                  </LineChart>
                </ResponsiveContainer>
              </div>
            )}
          </Card>
          <Card>
            <CardTitle>Rubric averages</CardTitle>
            <ul className="mt-3 space-y-3">
              {dims.map(([k, v]) => (
                <li key={k} className="space-y-1">
                  <div className="flex justify-between gap-2 text-sm">
                    <span className="capitalize">{k.replace(/_/g, " ")}</span>
                    <span className="tabular-nums text-muted">{v} / 5</span>
                  </div>
                  <div className="h-1.5 overflow-hidden rounded-full bg-surface-muted" aria-hidden>
                    <div className="h-full rounded-full bg-primary" style={{ width: `${(v / 5) * 100}%` }} />
                  </div>
                </li>
              ))}
            </ul>
          </Card>
        </div>
      )}
    </>
  );
}

function TopicTable({ title, rows, extraHead }: {
  title: string;
  rows: ({ topic: string; category: string; extra?: string } & Accuracy)[];
  extraHead?: string;
}) {
  return (
    <Card className="mt-4">
      <CardTitle>{title}</CardTitle>
      <div className="mt-2 overflow-x-auto">
        <table className="w-full min-w-[520px] text-sm">
          <thead className="text-left text-xs uppercase tracking-wide text-muted">
            <tr>
              <th scope="col" className="py-2 pr-3 font-medium">Topic</th>
              <th scope="col" className="py-2 pr-3 font-medium">Section</th>
              <th scope="col" className="py-2 pr-3 font-medium">Correct</th>
              <th scope="col" className="py-2 pr-3 font-medium">Accuracy</th>
              {extraHead && <th scope="col" className="py-2 pr-3 font-medium">{extraHead}</th>}
            </tr>
          </thead>
          <tbody>
            {rows.map((t) => (
              <tr key={t.topic} className="border-t border-border transition-colors hover:bg-surface-muted">
                <td className="py-2 pr-3 font-medium">
                  <Link className="hover:text-primary hover:underline" href={`/questions?topic=${encodeURIComponent(t.topic)}`}>{t.topic}</Link>
                </td>
                <td className="py-2 pr-3 text-muted">{label(CATEGORY_LABELS, t.category)}</td>
                <td className="py-2 pr-3 tabular-nums">{t.correct}/{t.answered}</td>
                <td className="py-2 pr-3"><Meter value={t.accuracy} /></td>
                {extraHead && <td className="py-2 pr-3 tabular-nums text-muted">{t.extra}</td>}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </Card>
  );
}

function SimpleTable({ head, rows }: { head: string[]; rows: string[][] }) {
  return (
    <div className="mt-2 overflow-x-auto">
      <table className="w-full text-sm">
        <thead className="text-left text-xs uppercase tracking-wide text-muted">
          <tr>{head.map((h) => <th key={h} scope="col" className="py-2 pr-3 font-medium">{h}</th>)}</tr>
        </thead>
        <tbody>
          {rows.map((r, i) => (
            <tr key={i} className="border-t border-border">{r.map((c, j) => <td key={j} className="py-2 pr-3 tabular-nums">{c}</td>)}</tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
