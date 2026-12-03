"use client";

import { Bot, Download, FileSpreadsheet, Gauge, RotateCcw, Save, ShieldCheck, Sparkles } from "lucide-react";
import { useMemo, useState } from "react";
import { Bar, BarChart, CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip as RTooltip, XAxis, YAxis } from "recharts";
import { axisProps, ChartFrame, ChartTooltip, gridProps, Legend, SERIES } from "@/components/charts/chart-kit";
import { Badge, Button, Card, Field, Input, KpiCard, PageHeader, Progress, SectionTitle, Select, Switch, Table, Tabs, Td, Textarea, Th, Tr, useToast } from "@/components/ui";
import { ADMIN_USERS, COUPONS, GROWTH_SERIES, PAYMENTS, REVENUE_SERIES } from "@/lib/mock/admin";
import { AdminGate, type DateRange, DateRangePicker, downloadCsv, inr, RANGE_LABEL, useCan } from "./common";

/* ---------------------------- AI configuration ---------------------------- */

type PlanLimits = { plan: string; model: string; messages: number; generations: number; hints: boolean; explanations: boolean };

const MODELS = [
  { id: "tutor-small", label: "Tutor Small", note: "Fast · lowest cost · good for hints" },
  { id: "tutor-large", label: "Tutor Large", note: "Best reasoning · step-by-step solutions" },
  { id: "generator-v2", label: "Question Generator v2", note: "Exam-pattern question drafting" },
];

const PROMPTS = {
  tutor: "You are PrepForge's tutor for Indian competitive exams. Guide the student with Socratic hints before revealing a solution. Use SI units, show every step, and flag common traps. Never invent facts about exam rules — say when you're unsure.",
  explanation: "Explain why the correct option is correct and why each distractor is wrong, in under 120 words. Reference the underlying concept by name so the student can revise it.",
  generator: "Draft original questions in the style of {exam} for {chapter} › {topic} at {difficulty} difficulty. Never copy previous-year papers. Include the answer key, a worked explanation and the concept tag. Mark output as 'AI-generated — needs review'.",
};

export function AiConfigAdmin() {
  return (
    <AdminGate permission="ai.configure">
      <AiInner />
    </AdminGate>
  );
}

function AiInner() {
  const toast = useToast();
  const [tab, setTab] = useState<"models" | "prompts" | "limits" | "safety">("models");
  const [routing, setRouting] = useState({ tutor: "tutor-large", hints: "tutor-small", explanations: "tutor-small", generator: "generator-v2" });
  const [temperature, setTemperature] = useState(0.3);
  const [prompts, setPrompts] = useState(PROMPTS);
  const [limits, setLimits] = useState<PlanLimits[]>([
    { plan: "Free", model: "tutor-small", messages: 25, generations: 0, hints: true, explanations: true },
    { plan: "Pro Monthly", model: "tutor-large", messages: 300, generations: 20, hints: true, explanations: true },
    { plan: "Pro Annual", model: "tutor-large", messages: 400, generations: 40, hints: true, explanations: true },
    { plan: "Institution", model: "tutor-large", messages: 600, generations: 200, hints: true, explanations: true },
  ]);
  const [safety, setSafety] = useState({ review: true, citations: true, pii: true, offtopic: true, answerReveal: false });
  const [dirty, setDirty] = useState(false);
  const mark = () => setDirty(true);

  return (
    <>
      <PageHeader
        eyebrow="Learning content"
        title="AI configuration"
        description="Choose models per feature, edit system prompts and set per-plan usage limits. Changes are audited."
        actions={
          <>
            <Button
              variant="secondary"
              disabled={!dirty}
              onClick={() => {
                setPrompts(PROMPTS);
                setTemperature(0.3);
                setDirty(false);
                toast({ title: "Changes discarded" });
              }}
            >
              <RotateCcw className="h-4 w-4" /> Discard
            </Button>
            <Button
              disabled={!dirty}
              onClick={() => {
                setDirty(false);
                toast({ tone: "success", title: "AI configuration saved", description: "Logged as ai.limit_changed in the audit log." });
              }}
            >
              <Save className="h-4 w-4" /> Save changes
            </Button>
          </>
        }
      />
      <div className="mb-4 grid grid-cols-2 gap-3 lg:grid-cols-4">
        <KpiCard label="AI messages today" value="182,340" delta={7.4} icon={Bot} />
        <KpiCard label="Questions generated (Dec)" value="1,240" delta={22} hint="312 awaiting review" icon={Sparkles} />
        <KpiCard label="p95 latency" value="1.8 s" delta={-12} invert icon={Gauge} />
        <KpiCard label="Monthly AI spend" value={inr(612000, true)} delta={4.1} invert hint="Budget ₹8.0 L" icon={ShieldCheck} />
      </div>
      <Card className="p-0">
        <div className="border-b border-border px-4 pt-2">
          <Tabs
            label="AI settings sections"
            value={tab}
            onChange={setTab}
            items={[
              { value: "models", label: "Models & routing" },
              { value: "prompts", label: "System prompts" },
              { value: "limits", label: "Plan limits" },
              { value: "safety", label: "Quality & safety" },
            ]}
          />
        </div>
        <div className="p-5">
          {tab === "models" && (
            <div className="grid gap-6 lg:grid-cols-[1fr_320px]">
              <div className="space-y-4">
                {(
                  [
                    ["tutor", "AI tutor chat", "Conversational doubt-solving in AI Practice"],
                    ["hints", "Hints", "Progressive hints during practice"],
                    ["explanations", "Answer explanations", "Generated when a question has no authored explanation"],
                    ["generator", "Question generator", "Drafts for the review queue"],
                  ] as const
                ).map(([key, label, note]) => (
                  <div key={key} className="flex flex-col gap-2 rounded-xl border border-border p-4 sm:flex-row sm:items-center">
                    <div className="flex-1">
                      <p className="font-medium">{label}</p>
                      <p className="text-sm text-muted">{note}</p>
                    </div>
                    <Select
                      aria-label={`${label} model`}
                      value={routing[key]}
                      onChange={(e) => {
                        setRouting({ ...routing, [key]: e.target.value });
                        mark();
                      }}
                      className="sm:w-56"
                    >
                      {MODELS.map((m) => (
                        <option key={m.id} value={m.id}>
                          {m.label}
                        </option>
                      ))}
                    </Select>
                  </div>
                ))}
              </div>
              <div className="space-y-4">
                <Card className="bg-surface-muted/50 shadow-none">
                  <label htmlFor="temp" className="text-sm font-medium">
                    Creativity (temperature)
                  </label>
                  <div className="mt-3 flex items-center gap-3">
                    <input
                      id="temp"
                      type="range"
                      min={0}
                      max={1}
                      step={0.05}
                      value={temperature}
                      onChange={(e) => {
                        setTemperature(Number(e.target.value));
                        mark();
                      }}
                      className="flex-1 accent-[var(--primary)]"
                    />
                    <span className="w-10 text-right font-mono text-sm tnum">{temperature.toFixed(2)}</span>
                  </div>
                  <p className="mt-2 text-xs text-muted">Keep low (0.2–0.4) for accurate solutions. The generator uses its own setting.</p>
                </Card>
                <Card className="bg-surface-muted/50 shadow-none">
                  <p className="text-sm font-medium">Available models</p>
                  <ul className="mt-2 space-y-2 text-sm">
                    {MODELS.map((m) => (
                      <li key={m.id}>
                        <span className="font-medium">{m.label}</span>
                        <span className="block text-xs text-muted">{m.note}</span>
                      </li>
                    ))}
                  </ul>
                </Card>
              </div>
            </div>
          )}

          {tab === "prompts" && (
            <div className="space-y-5">
              {(
                [
                  ["tutor", "Tutor system prompt"],
                  ["explanation", "Explanation prompt"],
                  ["generator", "Question generator prompt"],
                ] as const
              ).map(([k, label]) => (
                <Field key={k} label={label} htmlFor={`p-${k}`} hint={`${prompts[k].length} characters${k === "generator" ? " · variables: {exam} {chapter} {topic} {difficulty}" : ""}`}>
                  <Textarea
                    id={`p-${k}`}
                    rows={4}
                    value={prompts[k]}
                    onChange={(e) => {
                      setPrompts({ ...prompts, [k]: e.target.value });
                      mark();
                    }}
                    className="font-mono text-[13px]"
                  />
                </Field>
              ))}
            </div>
          )}

          {tab === "limits" && (
            <Table>
              <thead>
                <tr>
                  <Th>Plan</Th>
                  <Th>Tutor model</Th>
                  <Th>AI messages / day</Th>
                  <Th>Custom generations / month</Th>
                  <Th>Hints</Th>
                </tr>
              </thead>
              <tbody>
                {limits.map((l, i) => {
                  const up = (p: Partial<PlanLimits>) => {
                    setLimits(limits.map((x, j) => (j === i ? { ...x, ...p } : x)));
                    mark();
                  };
                  return (
                    <Tr key={l.plan}>
                      <Td className="font-medium">{l.plan}</Td>
                      <Td>
                        <Select aria-label={`${l.plan} model`} value={l.model} onChange={(e) => up({ model: e.target.value })} className="w-40">
                          {MODELS.filter((m) => m.id !== "generator-v2").map((m) => (
                            <option key={m.id} value={m.id}>
                              {m.label}
                            </option>
                          ))}
                        </Select>
                      </Td>
                      <Td>
                        <Input aria-label={`${l.plan} messages per day`} type="number" min={0} value={l.messages} onChange={(e) => up({ messages: Number(e.target.value) })} className="w-28" />
                      </Td>
                      <Td>
                        <Input aria-label={`${l.plan} generations per month`} type="number" min={0} value={l.generations} onChange={(e) => up({ generations: Number(e.target.value) })} className="w-28" />
                      </Td>
                      <Td>
                        <Switch label={`Hints for ${l.plan}`} checked={l.hints} onChange={(v) => up({ hints: v })} />
                      </Td>
                    </Tr>
                  );
                })}
              </tbody>
            </Table>
          )}

          {tab === "safety" && (
            <div className="grid gap-4 lg:grid-cols-2">
              <div className="space-y-4">
                <Switch label="Require human review for AI-generated questions" description="Generated questions land in the review queue as drafts and never publish automatically." checked={safety.review} onChange={(v) => { setSafety({ ...safety, review: v }); mark(); }} />
                <Switch label="Attach concept references to explanations" description="Each explanation names the chapter and concept it relies on." checked={safety.citations} onChange={(v) => { setSafety({ ...safety, citations: v }); mark(); }} />
                <Switch label="Redact personal data from prompts" description="Strip phone numbers, emails and addresses before sending to the model." checked={safety.pii} onChange={(v) => { setSafety({ ...safety, pii: v }); mark(); }} />
                <Switch label="Keep the tutor on-topic" description="Politely decline requests unrelated to exam preparation." checked={safety.offtopic} onChange={(v) => { setSafety({ ...safety, offtopic: v }); mark(); }} />
                <Switch label="Allow full answer reveal during live mock tests" description="Off by default — the tutor is disabled while a timed test is running." checked={safety.answerReveal} onChange={(v) => { setSafety({ ...safety, answerReveal: v }); mark(); }} />
              </div>
              <Card className="bg-surface-muted/50 shadow-none">
                <p className="text-sm font-medium">Generated-content quality (last 30 days)</p>
                <div className="mt-4 space-y-4 text-sm">
                  {[
                    ["Accepted after review", 78, "success"],
                    ["Edited before publishing", 16, "warning"],
                    ["Rejected (wrong key / ambiguous)", 6, "danger"],
                  ].map(([l, v, tone]) => (
                    <div key={l as string}>
                      <div className="mb-1 flex justify-between">
                        <span>{l}</span>
                        <span className="font-medium tnum">{v}%</span>
                      </div>
                      <Progress value={v as number} tone={tone as "success"} label={l as string} />
                    </div>
                  ))}
                </div>
              </Card>
            </div>
          )}
        </div>
      </Card>
    </>
  );
}

/* --------------------------- Analytics & reports --------------------------- */

export function ReportsAdmin() {
  return (
    <AdminGate permission="reports.view">
      <ReportsInner />
    </AdminGate>
  );
}

const FUNNEL = [
  { stage: "Visited pricing", value: 41200 },
  { stage: "Started sign-up", value: 18600 },
  { stage: "Completed onboarding", value: 14100 },
  { stage: "Took first mock", value: 9800 },
  { stage: "Upgraded to Pro", value: 2140 },
];

function ReportsInner() {
  const toast = useToast();
  const canBilling = useCan("billing.view");
  const [range, setRange] = useState<DateRange>("12m");
  const months = range === "12m" ? 12 : range === "90d" ? 3 : 1;
  const revenue = REVENUE_SERIES.slice(-Math.max(months, 3)).map((r) => ({ month: r.month, Revenue: +(r.subscriptions + r.institutions + r.refunds).toFixed(2) }));
  const growth = GROWTH_SERIES.slice(-Math.max(months, 3));

  const byExam = useMemo(() => {
    const m = new Map<string, number>();
    ADMIN_USERS.forEach((u) => m.set(u.exam, (m.get(u.exam) ?? 0) + u.testsTaken));
    return [...m.entries()].map(([exam, tests]) => ({ exam, tests: tests * 61 })).sort((a, b) => b.tests - a.tests);
  }, []);

  const byPlan = useMemo(() => {
    const ok = PAYMENTS.filter((p) => p.status === "Succeeded" || p.status === "Partially refunded");
    const plans = ["Pro Monthly", "Pro Annual", "Institution"] as const;
    return plans.map((plan) => {
      const rows = ok.filter((p) => p.plan === plan);
      return { plan, payments: rows.length, gross: rows.reduce((a, p) => a + p.amount, 0) };
    });
  }, []);

  const total = revenue.reduce((a, r) => a + r.Revenue, 0);
  const reports = [
    { name: "Revenue by plan", desc: "Gross, refunds and net by plan and month", rows: () => byPlan.map((p) => ({ ...p })), billing: true },
    { name: "User growth", desc: "Signups, active and paid users by month", rows: () => growth.map((g) => ({ ...g })) },
    { name: "Coupon performance", desc: "Redemptions and discount given per coupon", rows: () => COUPONS.map(({ code, type, value, redemptions, limit, active }) => ({ code, type, value, redemptions, limit: limit ?? "unlimited", active })), billing: true },
    { name: "Engagement by exam", desc: "Mock tests taken per target exam", rows: () => byExam },
    { name: "Conversion funnel", desc: "Visitor → paid conversion steps", rows: () => FUNNEL },
  ].filter((r) => !r.billing || canBilling);

  return (
    <>
      <PageHeader
        eyebrow="Business"
        title="Analytics & reports"
        description={`${RANGE_LABEL[range]} · all figures from the demo dataset`}
        actions={<DateRangePicker value={range} onChange={setRange} />}
      />
      <div className="grid grid-cols-2 gap-3 lg:grid-cols-4">
        <KpiCard label="Net revenue" value={`₹${total.toFixed(1)} L`} delta={6.1} hint={RANGE_LABEL[range]} />
        <KpiCard label="ARPPU (monthly)" value="₹528" delta={2.3} />
        <KpiCard label="Paid conversion" value={`${((FUNNEL[4].value / FUNNEL[1].value) * 100).toFixed(1)}%`} delta={0.8} hint="of sign-ups" />
        <KpiCard label="Churn (monthly)" value="3.4%" delta={-0.6} invert />
      </div>

      <div className="mt-4 grid gap-4 xl:grid-cols-2">
        <Card>
          <SectionTitle title="Net revenue" description="₹ lakhs per month, after refunds" />
          <ChartFrame summary={`Net revenue ${revenue[0].month} to ${revenue[revenue.length - 1].month}, latest ₹${revenue[revenue.length - 1].Revenue} lakhs.`}>
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={revenue} margin={{ top: 8, right: 8, left: 0, bottom: 0 }}>
                <CartesianGrid {...gridProps} />
                <XAxis dataKey="month" {...axisProps} />
                <YAxis {...axisProps} width={40} tickFormatter={(v: number) => `₹${v}L`} />
                <RTooltip content={<ChartTooltip formatter={(v) => `₹${v.toFixed(2)} L`} />} cursor={{ stroke: "var(--border-strong)" }} />
                <Line type="monotone" dataKey="Revenue" stroke={SERIES.primary} strokeWidth={2} dot={{ r: 3 }} activeDot={{ r: 5 }} />
              </LineChart>
            </ResponsiveContainer>
          </ChartFrame>
        </Card>
        <Card>
          <SectionTitle title="Signups vs paid" description="Monthly new signups and paid users" />
          <ChartFrame summary="New signups and paid users per month.">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={growth} margin={{ top: 8, right: 8, left: 0, bottom: 0 }} barGap={2}>
                <CartesianGrid {...gridProps} />
                <XAxis dataKey="month" {...axisProps} />
                <YAxis {...axisProps} width={40} tickFormatter={(v: number) => `${(v / 1000).toFixed(0)}k`} />
                <RTooltip content={<ChartTooltip />} cursor={{ fill: "var(--surface-muted)" }} />
                <Bar dataKey="signups" name="New signups" fill={SERIES.primary} radius={[4, 4, 0, 0]} />
                <Bar dataKey="paid" name="Paid users" fill={SERIES.Mathematics} radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </ChartFrame>
          <Legend
            className="mt-2"
            items={[
              { label: "New signups", color: SERIES.primary },
              { label: "Paid users", color: SERIES.Mathematics },
            ]}
          />
        </Card>
      </div>

      <div className="mt-4 grid gap-4 xl:grid-cols-2">
        <Card>
          <SectionTitle title="Conversion funnel" description="Last 30 days" />
          <ol className="space-y-3">
            {FUNNEL.map((f, i) => {
              const pct = (f.value / FUNNEL[0].value) * 100;
              const step = i ? (f.value / FUNNEL[i - 1].value) * 100 : 100;
              return (
                <li key={f.stage}>
                  <div className="mb-1 flex items-baseline justify-between text-sm">
                    <span>{f.stage}</span>
                    <span className="tnum">
                      <span className="font-medium">{f.value.toLocaleString("en-IN")}</span>
                      {i > 0 && <span className="ml-2 text-xs text-muted">{step.toFixed(0)}% of previous</span>}
                    </span>
                  </div>
                  <div className="h-2.5 rounded-full bg-surface-muted">
                    <div className="h-full rounded-full bg-[var(--chart-1)]" style={{ width: `${pct}%` }} />
                  </div>
                </li>
              );
            })}
          </ol>
        </Card>
        <Card>
          <SectionTitle title="Mock tests by target exam" description={RANGE_LABEL[range]} />
          <ul className="space-y-3">
            {byExam.map((e) => (
              <li key={e.exam} className="grid grid-cols-[96px_1fr_64px] items-center gap-3 text-sm">
                <span className="truncate">{e.exam}</span>
                <div className="h-2.5 rounded-full bg-surface-muted">
                  <div className="h-full rounded-full bg-[var(--chart-1)]" style={{ width: `${(e.tests / byExam[0].tests) * 100}%` }} />
                </div>
                <span className="text-right font-medium tnum">{(e.tests / 1000).toFixed(1)}k</span>
              </li>
            ))}
          </ul>
        </Card>
      </div>

      {canBilling && (
        <Card className="mt-4 p-0">
          <div className="p-5 pb-3">
            <SectionTitle title="Revenue by plan" description="Successful payments in the demo ledger" className="mb-0" />
          </div>
          <Table>
            <thead>
              <tr>
                <Th>Plan</Th>
                <Th className="text-right">Payments</Th>
                <Th className="text-right">Gross</Th>
                <Th className="text-right">Share</Th>
              </tr>
            </thead>
            <tbody>
              {byPlan.map((p) => {
                const all = byPlan.reduce((a, x) => a + x.gross, 0);
                return (
                  <Tr key={p.plan}>
                    <Td className="font-medium">{p.plan}</Td>
                    <Td className="text-right tnum">{p.payments}</Td>
                    <Td className="text-right tnum">{inr(p.gross)}</Td>
                    <Td className="text-right tnum">{((p.gross / all) * 100).toFixed(1)}%</Td>
                  </Tr>
                );
              })}
            </tbody>
          </Table>
        </Card>
      )}

      <Card className="mt-4">
        <SectionTitle title="Scheduled & on-demand reports" description="Download as CSV. Scheduled reports email the finance and growth teams on the 1st of each month." />
        <ul className="divide-y divide-border">
          {reports.map((r) => (
            <li key={r.name} className="flex flex-col gap-2 py-3 sm:flex-row sm:items-center">
              <FileSpreadsheet className="hidden h-5 w-5 text-muted sm:block" />
              <div className="flex-1">
                <p className="font-medium">{r.name}</p>
                <p className="text-sm text-muted">{r.desc}</p>
              </div>
              <Badge tone="outline">Monthly</Badge>
              <Button
                size="sm"
                variant="secondary"
                onClick={() => {
                  const rows = r.rows() as Record<string, unknown>[];
                  downloadCsv(`${r.name.toLowerCase().replace(/\s+/g, "-")}.csv`, rows);
                  toast({ title: "Report downloaded", description: `${r.name} · ${rows.length} rows` });
                }}
              >
                <Download className="h-3.5 w-3.5" /> CSV
              </Button>
            </li>
          ))}
        </ul>
      </Card>
    </>
  );
}
