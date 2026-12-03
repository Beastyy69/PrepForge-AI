"use client";

import { ArrowRight, Clock, Download, Gauge, Lightbulb, ShieldCheck, Target, TrendingDown, TrendingUp, Trophy } from "lucide-react";
import { useMemo, useState } from "react";
import { Area, AreaChart, Bar, BarChart, CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip as RTooltip, XAxis, YAxis } from "recharts";
import { axisProps, ChartFrame, ChartTooltip, gridProps, Legend, SERIES } from "@/components/charts/chart-kit";
import { Badge, Button, Card, KpiCard, LinkButton, PageHeader, Progress, SectionTitle, SegmentedControl, Tabs, useToast } from "@/components/ui";
import { ACCURACY_BY_SUBJECT, DIFFICULTY_ACCURACY, MASTERY, SCORE_TREND, TIME_SPENT, fmtDay } from "@/lib/mock/student";
import { cn } from "@/lib/utils";

type Range = "4" | "7";
type SubjectKey = "physics" | "chemistry" | "maths";

export function Analytics() {
  const toast = useToast();
  const [range, setRange] = useState<Range>("7");
  const [subjects, setSubjects] = useState<SubjectKey[]>(["physics", "chemistry", "maths"]);
  const [tableView, setTableView] = useState(false);
  const [subjectTab, setSubjectTab] = useState<"All" | "Physics" | "Chemistry" | "Mathematics">("All");

  const trend = SCORE_TREND.slice(-Number(range));
  const first = trend[0];
  const last = trend[trend.length - 1];
  const totalMin = TIME_SPENT.reduce((a, d) => a + d.Physics + d.Chemistry + d.Mathematics, 0);
  const mastery = useMemo(() => MASTERY.filter((m) => subjectTab === "All" || m.subject === subjectTab).sort((a, b) => b.mastery - a.mastery), [subjectTab]);
  const strengths = [...MASTERY].sort((a, b) => b.mastery - a.mastery).slice(0, 4);
  const weaknesses = [...MASTERY].sort((a, b) => a.mastery - b.mastery).slice(0, 4);

  return (
    <>
      <PageHeader
        eyebrow="Performance analytics"
        title="Where your marks come from — and where they go"
        description="Built from 7 full mocks, 1 chapter test and 2,735 practice answers."
        actions={
          <>
            <SegmentedControl
              label="Date range"
              value={range}
              onChange={setRange}
              options={[
                { value: "4", label: "Last 4 mocks" },
                { value: "7", label: "All mocks" },
              ]}
            />
            <Button variant="secondary" onClick={() => toast({ title: "Report exported", description: "prepforge-analytics-dec-2026.pdf saved to Downloads (demo)." })}>
              <Download className="h-4 w-4" /> Export
            </Button>
          </>
        }
      />

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <KpiCard label="Latest mock score" value={`${last.score}/300`} delta={Math.round(((last.score - first.score) / first.score) * 100)} hint={`since ${first.name}`} icon={Trophy} />
        <KpiCard label="Percentile" value={last.percentile} delta={Math.round((last.percentile - first.percentile) * 10) / 10} hint="pts" icon={TrendingUp} />
        <KpiCard label="Overall accuracy" value="66%" delta={4} hint="vs previous 2 weeks" icon={Target} />
        <KpiCard label="Study time (14 days)" value={`${Math.round(totalMin / 60)}h`} hint={`${Math.round(totalMin / 14)} min/day average`} icon={Clock} />
      </div>

      <div className="mt-4 grid gap-4 xl:grid-cols-[1.6fr_1fr]">
        <Card>
          <SectionTitle
            title="Score trend"
            description="Your total score vs the cohort average (out of 300)"
            action={
              <button type="button" onClick={() => setTableView((t) => !t)} className="text-xs font-medium text-primary hover:underline" aria-pressed={tableView}>
                {tableView ? "Show chart" : "Show table"}
              </button>
            }
          />
          {tableView ? (
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="text-left text-xs text-muted">
                    <th className="py-2 font-medium">Mock</th>
                    <th className="py-2 font-medium">Date</th>
                    <th className="py-2 font-medium">Score</th>
                    <th className="py-2 font-medium">Cohort avg</th>
                    <th className="py-2 font-medium">Percentile</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-border tnum">
                  {trend.map((t) => (
                    <tr key={t.name}>
                      <td className="py-2 font-medium">{t.name}</td>
                      <td className="py-2 text-muted">{fmtDay(t.date, { day: "numeric", month: "short" })}</td>
                      <td className="py-2">{t.score}</td>
                      <td className="py-2">{t.average}</td>
                      <td className="py-2">{t.percentile}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : (
            <>
              <ChartFrame summary={`Score rose from ${first.score} to ${last.score}; cohort average ${last.average}.`} height={260}>
                <ResponsiveContainer width="100%" height="100%">
                  <AreaChart data={trend} margin={{ top: 8, right: 8, left: 0, bottom: 0 }}>
                    <defs>
                      <linearGradient id="scoreFill" x1="0" y1="0" x2="0" y2="1">
                        <stop offset="0%" stopColor="var(--chart-1)" stopOpacity={0.22} />
                        <stop offset="100%" stopColor="var(--chart-1)" stopOpacity={0} />
                      </linearGradient>
                    </defs>
                    <CartesianGrid {...gridProps} />
                    <XAxis dataKey="name" {...axisProps} />
                    <YAxis {...axisProps} width={32} domain={[100, 220]} />
                    <RTooltip content={<ChartTooltip />} cursor={{ stroke: "var(--border-strong)" }} />
                    <Area type="monotone" dataKey="average" name="Cohort average" stroke={SERIES.muted} strokeDasharray="4 4" strokeWidth={2} fill="none" dot={false} />
                    <Area type="monotone" dataKey="score" name="Your score" stroke={SERIES.primary} strokeWidth={2} fill="url(#scoreFill)" dot={{ r: 4, fill: "var(--chart-1)", stroke: "var(--surface)", strokeWidth: 2 }} activeDot={{ r: 5 }} />
                  </AreaChart>
                </ResponsiveContainer>
              </ChartFrame>
              <Legend
                className="mt-2"
                items={[
                  { label: "Your score", color: "var(--chart-1)" },
                  { label: "Cohort average", color: "var(--chart-muted)", dashed: true },
                ]}
              />
            </>
          )}
        </Card>

        <Card>
          <SectionTitle title="Accuracy by subject" description="Share of attempted questions answered correctly" />
          <ul className="space-y-5">
            {ACCURACY_BY_SUBJECT.map((s) => (
              <li key={s.subject}>
                <div className="flex items-baseline justify-between text-sm">
                  <span className="flex items-center gap-2 font-medium">
                    <span className="h-2.5 w-2.5 rounded-full" style={{ background: SERIES[s.subject as keyof typeof SERIES] }} />
                    {s.subject}
                  </span>
                  <span className="font-semibold tnum">{s.accuracy}%</span>
                </div>
                <div className="mt-2 h-2.5 overflow-hidden rounded-full bg-surface-muted">
                  <div className="h-full rounded-full" style={{ width: `${s.accuracy}%`, background: SERIES[s.subject as keyof typeof SERIES] }} />
                </div>
                <p className="mt-1.5 text-xs text-muted tnum">
                  {s.attempted.toLocaleString("en-IN")} attempted · {Math.floor(s.avgTimeSec / 60)}m {s.avgTimeSec % 60}s per question
                </p>
              </li>
            ))}
          </ul>
          <div className="mt-5 border-t border-border pt-4">
            <p className="mb-3 text-xs font-medium text-muted">Accuracy by difficulty</p>
            <div className="grid grid-cols-3 gap-2">
              {DIFFICULTY_ACCURACY.map((d) => (
                <div key={d.level} className="rounded-xl bg-surface-muted/70 p-3 text-center">
                  <p className="text-xs text-muted">{d.level}</p>
                  <p className={cn("text-lg font-semibold tnum", d.accuracy < 50 && "text-danger")}>{d.accuracy}%</p>
                </div>
              ))}
            </div>
          </div>
        </Card>
      </div>

      <div className="mt-4 grid gap-4 xl:grid-cols-2">
        <Card>
          <SectionTitle title="Time spent per day" description="Minutes by subject, last 14 days" />
          <ChartFrame summary={`Daily study minutes by subject; ${Math.round(totalMin / 14)} minutes per day on average.`} height={240}>
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={TIME_SPENT} margin={{ top: 4, right: 4, left: 0, bottom: 0 }} barCategoryGap="22%">
                <CartesianGrid {...gridProps} />
                <XAxis dataKey="label" {...axisProps} interval={1} />
                <YAxis {...axisProps} width={32} />
                <RTooltip content={<ChartTooltip unit=" min" />} cursor={{ fill: "var(--surface-muted)" }} />
                <Bar dataKey="Physics" stackId="t" fill={SERIES.Physics} stroke="var(--surface)" strokeWidth={2} />
                <Bar dataKey="Chemistry" stackId="t" fill={SERIES.Chemistry} stroke="var(--surface)" strokeWidth={2} />
                <Bar dataKey="Mathematics" stackId="t" fill={SERIES.Mathematics} stroke="var(--surface)" strokeWidth={2} radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </ChartFrame>
          <Legend
            className="mt-2"
            items={[
              { label: "Physics", color: SERIES.Physics },
              { label: "Chemistry", color: SERIES.Chemistry },
              { label: "Mathematics", color: SERIES.Mathematics },
            ]}
          />
        </Card>

        <Card>
          <SectionTitle
            title="Subject scores across mocks"
            description="Out of 100 per subject"
            action={
              <div className="flex gap-1" role="group" aria-label="Toggle subjects">
                {(
                  [
                    ["physics", "Phy", SERIES.Physics],
                    ["chemistry", "Chem", SERIES.Chemistry],
                    ["maths", "Maths", SERIES.Mathematics],
                  ] as const
                ).map(([k, l, c]) => {
                  const on = subjects.includes(k);
                  return (
                    <button
                      key={k}
                      type="button"
                      aria-pressed={on}
                      onClick={() => setSubjects((s) => (on ? (s.length > 1 ? s.filter((x) => x !== k) : s) : [...s, k]))}
                      className={cn("flex items-center gap-1.5 rounded-md border px-2 py-1 text-xs", on ? "border-border-strong bg-surface" : "border-transparent text-muted opacity-60")}
                    >
                      <span className="h-2 w-2 rounded-full" style={{ background: c }} /> {l}
                    </button>
                  );
                })}
              </div>
            }
          />
          <ChartFrame summary={`Latest: Physics ${last.physics}, Chemistry ${last.chemistry}, Mathematics ${last.maths}.`} height={240}>
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={trend} margin={{ top: 8, right: 8, left: 0, bottom: 0 }}>
                <CartesianGrid {...gridProps} />
                <XAxis dataKey="name" {...axisProps} />
                <YAxis {...axisProps} width={28} domain={[30, 90]} />
                <RTooltip content={<ChartTooltip />} cursor={{ stroke: "var(--border-strong)" }} />
                {subjects.includes("physics") && <Line type="monotone" dataKey="physics" name="Physics" stroke={SERIES.Physics} strokeWidth={2} dot={{ r: 3.5, stroke: "var(--surface)", strokeWidth: 2, fill: SERIES.Physics }} />}
                {subjects.includes("chemistry") && <Line type="monotone" dataKey="chemistry" name="Chemistry" stroke={SERIES.Chemistry} strokeWidth={2} dot={{ r: 3.5, stroke: "var(--surface)", strokeWidth: 2, fill: SERIES.Chemistry }} />}
                {subjects.includes("maths") && <Line type="monotone" dataKey="maths" name="Mathematics" stroke={SERIES.Mathematics} strokeWidth={2} dot={{ r: 3.5, stroke: "var(--surface)", strokeWidth: 2, fill: SERIES.Mathematics }} />}
              </LineChart>
            </ResponsiveContainer>
          </ChartFrame>
          <Legend
            className="mt-2"
            items={[
              { label: "Physics", color: SERIES.Physics },
              { label: "Chemistry", color: SERIES.Chemistry },
              { label: "Mathematics", color: SERIES.Mathematics },
            ].filter((_, i) => subjects.includes((["physics", "chemistry", "maths"] as SubjectKey[])[i]))}
          />
        </Card>
      </div>

      <div className="mt-4 grid gap-4 lg:grid-cols-3">
        <Card className="lg:col-span-2">
          <SectionTitle title="Improvement suggestions" description="Ranked by estimated marks gained per hour of effort" />
          <ol className="space-y-3">
            {[
              { icon: Gauge, title: "Skip-and-return on hard Maths questions", text: "You spend 2m 51s on Hard maths questions at 41% accuracy. Skipping on first pass and returning after Chemistry would free ~11 minutes per mock.", gain: "+6–9 marks", href: "/dashboard/mock-tests" },
              { icon: Target, title: "Drill Definite Integration properties", text: "King's property and odd/even shortcuts appear in 2–3 questions per paper. Your accuracy is 38% on these.", gain: "+8 marks", href: "/dashboard/practice?topic=Definite%20Integration" },
              { icon: Lightbulb, title: "Fix sign errors in Current Electricity", text: "4 of your last 6 Kirchhoff mistakes were EMF sign errors. A 20-minute targeted set should fix the habit.", gain: "+4 marks", href: "/dashboard/practice?topic=Current%20Electricity" },
              { icon: ShieldCheck, title: "Keep Chemistry warm, not hot", text: "Chemistry is your strongest subject (74%). Two short revision blocks a week are enough to hold it.", gain: "Protects ~70 marks", href: "/dashboard/revision" },
            ].map((s, i) => (
              <li key={s.title} className="flex gap-4 rounded-xl border border-border p-4 transition-colors hover:border-border-strong">
                <span className="grid h-9 w-9 shrink-0 place-items-center rounded-lg bg-primary-soft text-primary">
                  <s.icon className="h-4 w-4" />
                </span>
                <div className="min-w-0 flex-1">
                  <p className="flex flex-wrap items-center gap-2 text-sm font-semibold">
                    <span className="text-muted tnum">{i + 1}.</span> {s.title} <Badge tone="success">{s.gain}</Badge>
                  </p>
                  <p className="mt-1 text-sm text-muted">{s.text}</p>
                </div>
                <LinkButton href={s.href} variant="ghost" size="icon-sm" aria-label={`Act on: ${s.title}`} className="self-center">
                  <ArrowRight className="h-4 w-4" />
                </LinkButton>
              </li>
            ))}
          </ol>
        </Card>
        <Card>
          <SectionTitle title="Strengths & weaknesses" />
          <p className="mb-2 flex items-center gap-1.5 text-xs font-semibold text-success">
            <TrendingUp className="h-3.5 w-3.5" /> Strengths
          </p>
          <ul className="space-y-2">
            {strengths.map((m) => (
              <li key={m.chapter} className="flex items-center justify-between text-sm">
                <span className="truncate">{m.chapter}</span>
                <span className="font-semibold text-success tnum">{m.mastery}%</span>
              </li>
            ))}
          </ul>
          <p className="mb-2 mt-5 flex items-center gap-1.5 text-xs font-semibold text-danger">
            <TrendingDown className="h-3.5 w-3.5" /> Needs work
          </p>
          <ul className="space-y-2">
            {weaknesses.map((m) => (
              <li key={m.chapter} className="flex items-center justify-between text-sm">
                <span className="truncate">{m.chapter}</span>
                <span className="font-semibold text-danger tnum">{m.mastery}%</span>
              </li>
            ))}
          </ul>
          <LinkButton href="/dashboard/weak-topics" variant="secondary" className="mt-5 w-full">
            Open weak-topic plan
          </LinkButton>
        </Card>
      </div>

      <Card className="mt-4">
        <SectionTitle title="Chapter mastery" description="Mastery combines accuracy, speed and recency" />
        <Tabs label="Filter chapters by subject" value={subjectTab} onChange={setSubjectTab} items={(["All", "Physics", "Chemistry", "Mathematics"] as const).map((v) => ({ value: v, label: v }))} className="mb-4" />
        <div className="grid gap-x-8 gap-y-4 md:grid-cols-2">
          {mastery.map((m) => (
            <div key={m.chapter}>
              <div className="flex items-center justify-between text-sm">
                <span className="truncate font-medium">{m.chapter}</span>
                <span className="flex items-center gap-2 text-xs text-muted tnum">
                  {m.accuracy}% acc · {m.avgTimeSec}s
                  <span className={cn("w-10 text-right text-sm font-semibold", m.mastery < 50 ? "text-danger" : m.mastery < 65 ? "text-warning" : "text-foreground")}>{m.mastery}%</span>
                </span>
              </div>
              <Progress value={m.mastery} tone={m.mastery < 50 ? "danger" : m.mastery < 65 ? "warning" : "primary"} className="mt-1.5 h-2" label={`${m.chapter} mastery`} />
            </div>
          ))}
        </div>
      </Card>
    </>
  );
}
