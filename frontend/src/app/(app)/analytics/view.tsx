"use client";

import { useState } from "react";
import { Bar, BarChart, CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import { Alert, Button, Card, CardTitle, EmptyState, LoadState, PageHeader, Stat } from "@/components/ui";
import { api } from "@/lib/api";
import { useApi } from "@/lib/use-api";
import { CATEGORY_LABELS, label } from "@/lib/utils";

type Overview = {
  objective_assessments: {
    label: string;
    attempts: number;
    average_percentage: number | null;
    history: { id: number; title: string; date: string; percentage: number | null }[];
    category_accuracy: { category: string; answered: number; correct: number; accuracy: number | null }[];
    topic_accuracy: { topic: string; category: string; answered: number; correct: number; accuracy: number | null; avg_time_seconds: number | null }[];
    weak_topics: { topic: string; accuracy: number }[];
    weak_topic_rule: string;
  };
  ai_practice_feedback: {
    label: string;
    completed_interviews: number;
    trend: { id: number; date: string; interview_type: string; overall_practice_score: number | null }[];
    dimension_averages: Record<string, number>;
  };
  coding: { submissions: number; problems_solved: number };
};

// Chart styling: one hue (primary), thin marks, recessive grid/axes, tooltip on every chart.
const axis = { tick: { fontSize: 12, fill: "var(--muted)" }, stroke: "var(--border)" };
const tooltipStyle = {
  contentStyle: { background: "var(--surface)", border: "1px solid var(--border)", borderRadius: 6, fontSize: 12, color: "var(--foreground)" },
  cursor: { stroke: "var(--border)", fill: "var(--surface-muted)" },
};
const shortDate = (d: string) => new Date(d).toLocaleDateString(undefined, { day: "numeric", month: "short" });

export default function AnalyticsPage() {
  const { data, loading, error, reload } = useApi(() => api<Overview>("/analytics/overview"));
  const [tables, setTables] = useState(false);
  if (!data) return <LoadState loading={loading} error={error} onRetry={reload} />;
  const o = data.objective_assessments;
  const ai = data.ai_practice_feedback;
  const history = o.history.map((h) => ({ ...h, label: shortDate(h.date) }));
  const categories = o.category_accuracy.filter((c) => c.accuracy != null).map((c) => ({ ...c, name: label(CATEGORY_LABELS, c.category) }));
  const trend = ai.trend.filter((t) => t.overall_practice_score != null).map((t) => ({ ...t, label: shortDate(t.date) }));

  return (
    <>
      <PageHeader
        title="Analytics"
        description="Your progress over time."
        actions={<Button variant="secondary" size="sm" onClick={() => setTables(!tables)} aria-pressed={tables}>{tables ? "Show charts" : "Show as tables"}</Button>}
      />

      <section aria-labelledby="objective">
        <h2 id="objective" className="text-lg font-semibold">Objective assessment results</h2>
        <p className="mb-3 text-sm text-muted">{o.label}</p>
        {o.attempts === 0 ? (
          <EmptyState title="No completed assessments yet">Take an assessment to see accuracy by topic.</EmptyState>
        ) : (
          <>
            <div className="grid gap-4 sm:grid-cols-3">
              <Stat label="Completed tests" value={o.attempts} />
              <Stat label="Average score" value={o.average_percentage != null ? `${o.average_percentage}%` : "-"} />
              <Stat label="Coding problems solved" value={data.coding.problems_solved} hint={`${data.coding.submissions} submissions`} />
            </div>
            <div className="mt-4 grid gap-4 lg:grid-cols-2">
              <Card>
                <CardTitle>Score per test (%)</CardTitle>
                {tables ? (
                  <SimpleTable head={["Test", "Date", "Score"]} rows={history.map((h) => [h.title, h.label, h.percentage != null ? `${h.percentage}%` : "-"])} />
                ) : (
                  <div className="mt-3 h-56">
                    <ResponsiveContainer>
                      <LineChart data={history} margin={{ top: 8, right: 12, left: -12, bottom: 0 }}>
                        <CartesianGrid stroke="var(--border)" strokeDasharray="3 3" vertical={false} />
                        <XAxis dataKey="label" {...axis} />
                        <YAxis domain={[0, 100]} {...axis} />
                        <Tooltip {...tooltipStyle} formatter={(v) => [`${v}%`, "Score"]} labelFormatter={(_, p) => p?.[0]?.payload?.title ?? ""} />
                        <Line isAnimationActive={false} dataKey="percentage" stroke="var(--primary)" strokeWidth={2} dot={{ r: 4, strokeWidth: 2, fill: "var(--surface)" }} activeDot={{ r: 5 }} />
                      </LineChart>
                    </ResponsiveContainer>
                  </div>
                )}
              </Card>
              <Card>
                <CardTitle>Accuracy by section (%)</CardTitle>
                {tables ? (
                  <SimpleTable head={["Section", "Correct", "Accuracy"]} rows={categories.map((c) => [c.name, `${c.correct}/${c.answered}`, `${c.accuracy}%`])} />
                ) : (
                  <div className="mt-3 h-56">
                    <ResponsiveContainer>
                      <BarChart data={categories} layout="vertical" margin={{ top: 4, right: 12, left: 8, bottom: 0 }} barCategoryGap={6}>
                        <CartesianGrid stroke="var(--border)" strokeDasharray="3 3" horizontal={false} />
                        <XAxis type="number" domain={[0, 100]} {...axis} />
                        <YAxis type="category" dataKey="name" width={150} {...axis} />
                        <Tooltip {...tooltipStyle} formatter={(v, _n, p) => [`${v}% (${p.payload.correct}/${p.payload.answered})`, "Accuracy"]} />
                        <Bar isAnimationActive={false} dataKey="accuracy" fill="var(--primary)" radius={[0, 4, 4, 0]} maxBarSize={18} />
                      </BarChart>
                    </ResponsiveContainer>
                  </div>
                )}
              </Card>
            </div>

            <Card className="mt-4">
              <CardTitle>Weak topics</CardTitle>
              <p className="text-xs text-muted">{o.weak_topic_rule}</p>
              {o.weak_topics.length ? (
                <ul className="mt-2 flex flex-wrap gap-2 text-sm">
                  {o.weak_topics.map((t) => <li key={t.topic} className="rounded-md border border-border px-2 py-1">{t.topic}: {t.accuracy}%</li>)}
                </ul>
              ) : (
                <p className="mt-2 text-sm text-muted">None identified yet.</p>
              )}
            </Card>

            <Card className="mt-4 overflow-x-auto">
              <CardTitle>Topic accuracy and time</CardTitle>
              <SimpleTable
                head={["Topic", "Section", "Correct", "Accuracy", "Avg time"]}
                rows={o.topic_accuracy.map((t) => [
                  t.topic,
                  label(CATEGORY_LABELS, t.category),
                  `${t.correct}/${t.answered}`,
                  t.accuracy != null ? `${t.accuracy}%` : "-",
                  t.avg_time_seconds != null ? `${t.avg_time_seconds}s` : "-",
                ])}
              />
            </Card>
          </>
        )}
      </section>

      <section aria-labelledby="ai" className="mt-10">
        <h2 id="ai" className="text-lg font-semibold">Interview practice feedback</h2>
        <Alert tone="info" className="mb-3 mt-2">{ai.label}</Alert>
        {trend.length === 0 ? (
          <EmptyState title="No completed interviews yet" />
        ) : (
          <div className="grid gap-4 lg:grid-cols-2">
            <Card>
              <CardTitle>Practice score per interview (1-5)</CardTitle>
              {tables ? (
                <SimpleTable head={["Date", "Type", "Score"]} rows={trend.map((t) => [t.label, t.interview_type, String(t.overall_practice_score)])} />
              ) : (
                <div className="mt-3 h-56">
                  <ResponsiveContainer>
                    <LineChart data={trend} margin={{ top: 8, right: 12, left: -20, bottom: 0 }}>
                      <CartesianGrid stroke="var(--border)" strokeDasharray="3 3" vertical={false} />
                      <XAxis dataKey="label" {...axis} />
                      <YAxis domain={[1, 5]} ticks={[1, 2, 3, 4, 5]} {...axis} />
                      <Tooltip {...tooltipStyle} formatter={(v) => [v, "Practice score"]} labelFormatter={(_, p) => p?.[0]?.payload?.interview_type ?? ""} />
                      <Line isAnimationActive={false} dataKey="overall_practice_score" stroke="var(--primary)" strokeWidth={2} dot={{ r: 4, strokeWidth: 2, fill: "var(--surface)" }} />
                    </LineChart>
                  </ResponsiveContainer>
                </div>
              )}
            </Card>
            <Card>
              <CardTitle>Rubric averages across interviews</CardTitle>
              <SimpleTable head={["Dimension", "Average (1-5)"]} rows={Object.entries(ai.dimension_averages).map(([k, v]) => [k, String(v)])} />
            </Card>
          </div>
        )}
        <p className="mt-4 text-xs text-muted">Camera observations are never included in analytics or scores.</p>
      </section>
    </>
  );
}

function SimpleTable({ head, rows }: { head: string[]; rows: string[][] }) {
  return (
    <table className="mt-2 w-full text-sm">
      <thead className="text-left text-muted">
        <tr>{head.map((h) => <th key={h} scope="col" className="py-1.5 pr-3 font-medium">{h}</th>)}</tr>
      </thead>
      <tbody>
        {rows.map((r, i) => (
          <tr key={i} className="border-t border-border">{r.map((c, j) => <td key={j} className="py-1.5 pr-3 capitalize-first">{c}</td>)}</tr>
        ))}
      </tbody>
    </table>
  );
}
