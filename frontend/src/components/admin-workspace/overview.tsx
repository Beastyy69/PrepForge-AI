"use client";

import { Activity, ArrowRight, BookCheck, CheckCircle2, ClipboardCheck, CreditCard, IndianRupee, Timer, UserCheck, Users, XCircle } from "lucide-react";
import Link from "next/link";
import { useState } from "react";
import { Area, AreaChart, Bar, BarChart, CartesianGrid, Line, LineChart, ResponsiveContainer, Tooltip as RTooltip, XAxis, YAxis } from "recharts";
import { axisProps, ChartFrame, ChartTooltip, gridProps, Legend, SERIES } from "@/components/charts/chart-kit";
import { Avatar, Badge, Button, Card, KpiCard, PageHeader, SectionTitle, useToast } from "@/components/ui";
import { ADMIN_USERS, CONTENT, DAILY_ACTIVITY, GROWTH_SERIES, KPI, PAYMENTS, RECENT_ACTIVITY, REVENUE_SERIES, TICKETS } from "@/lib/mock/admin";
import { useSession } from "@/lib/session";
import { cn } from "@/lib/utils";
import { type DateRange, DateRangePicker, downloadCsv, fmtDate, inr, RANGE_LABEL, StatusBadge } from "./common";

const RANGE_FACTOR: Record<DateRange, number> = { "7d": 0.24, "30d": 1, "90d": 2.9, "12m": 11.2 };
const MONTHS_FOR: Record<DateRange, number> = { "7d": 6, "30d": 6, "90d": 3, "12m": 12 };

export function AdminOverview() {
  const { user } = useSession();
  const toast = useToast();
  const [range, setRange] = useState<DateRange>("30d");
  const [queue, setQueue] = useState(CONTENT.filter((c) => c.status === "In review" || c.flagged));
  const f = RANGE_FACTOR[range];
  const months = GROWTH_SERIES.slice(-MONTHS_FOR[range]);
  const revenue = REVENUE_SERIES.slice(-MONTHS_FOR[range]).map((r) => ({ month: r.month, Subscriptions: Math.round(r.subscriptions * 10 * 10) / 10, Institutions: Math.round(r.institutions * 10 * 10) / 10 }));
  const activity = range === "7d" ? DAILY_ACTIVITY.slice(-7) : DAILY_ACTIVITY;

  const ticketCounts = (["Open", "Pending", "Resolved", "Closed"] as const).map((s) => ({ status: s, count: TICKETS.filter((t) => t.status === s).length * (range === "12m" ? 38 : range === "90d" ? 11 : 4) + (s === "Open" ? 3 : 0) }));
  const ticketTotal = ticketCounts.reduce((a, t) => a + t.count, 0);

  function exportOverview() {
    downloadCsv(`prepforge-overview-${range}.csv`, [
      { metric: "Total users", value: KPI.totalUsers },
      { metric: "Active users", value: KPI.activeUsers },
      { metric: "Paid users", value: KPI.paidUsers },
      { metric: "MRR (INR)", value: KPI.mrr },
      { metric: `Mock tests taken (${RANGE_LABEL[range]})`, value: Math.round(KPI.mockTests * f * 0.09) },
      { metric: `Question attempts (${RANGE_LABEL[range]})`, value: Math.round(KPI.questionAttempts * f * 0.09) },
      { metric: "Completion rate %", value: KPI.completionRate },
    ]);
    toast({ title: "Overview exported", description: `prepforge-overview-${range}.csv` });
  }

  return (
    <>
      <PageHeader
        eyebrow={`Welcome back, ${user?.name.split(" ")[0]}`}
        title="Platform overview"
        description={`${RANGE_LABEL[range]} · compared with the previous period`}
        actions={
          <>
            <DateRangePicker value={range} onChange={setRange} />
            <Button variant="secondary" onClick={exportOverview}>
              Export
            </Button>
          </>
        }
      />

      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <KpiCard label="Total users" value={KPI.totalUsers.toLocaleString("en-IN")} delta={range === "12m" ? 142 : 8.4} hint="vs prev. period" icon={Users} />
        <KpiCard label="Active users" value={Math.round(KPI.activeUsers * Math.min(1, 0.55 + f * 0.05)).toLocaleString("en-IN")} delta={6.2} hint={range === "7d" ? "WAU" : "MAU"} icon={UserCheck} />
        <KpiCard label="Paid users" value={KPI.paidUsers.toLocaleString("en-IN")} delta={4.9} hint={`${((KPI.paidUsers / KPI.totalUsers) * 100).toFixed(1)}% conversion`} icon={CreditCard} />
        <KpiCard label="MRR" value={inr(KPI.mrr, true)} delta={6.1} hint={`ARR ${inr(KPI.mrr * 12, true)}`} icon={IndianRupee} />
        <KpiCard label="Mock tests taken" value={Math.round(KPI.mockTests * f * 0.09).toLocaleString("en-IN")} delta={11.3} icon={Timer} />
        <KpiCard label="Question attempts" value={Math.round(KPI.questionAttempts * f * 0.09).toLocaleString("en-IN")} delta={9.8} icon={BookCheck} />
        <KpiCard label="Test completion rate" value={`${KPI.completionRate}%`} delta={-1.2} hint="started → submitted" icon={ClipboardCheck} />
        <KpiCard label="Open tickets" value={ticketCounts[0].count} delta={-14} invert hint="median reply 2h 10m" icon={Activity} />
      </div>

      <div className="mt-4 grid gap-4 xl:grid-cols-2">
        <Card>
          <SectionTitle title="User growth" description="Monthly active and paid users" />
          <ChartFrame summary={`Active users grew to ${months[months.length - 1].active.toLocaleString("en-IN")}; paid users ${months[months.length - 1].paid.toLocaleString("en-IN")}.`}>
            <ResponsiveContainer width="100%" height="100%">
              <LineChart data={months} margin={{ top: 8, right: 8, left: 0, bottom: 0 }}>
                <CartesianGrid {...gridProps} />
                <XAxis dataKey="month" {...axisProps} />
                <YAxis {...axisProps} width={44} tickFormatter={(v: number) => `${Math.round(v / 1000)}k`} />
                <RTooltip content={<ChartTooltip />} cursor={{ stroke: "var(--border-strong)" }} />
                <Line type="monotone" dataKey="active" name="Active users" stroke={SERIES.primary} strokeWidth={2} dot={false} activeDot={{ r: 5 }} />
                <Line type="monotone" dataKey="paid" name="Paid users" stroke={SERIES.Mathematics} strokeWidth={2} dot={false} activeDot={{ r: 5 }} />
                <Line type="monotone" dataKey="signups" name="New signups" stroke={SERIES.Chemistry} strokeWidth={2} strokeDasharray="4 3" dot={false} activeDot={{ r: 5 }} />
              </LineChart>
            </ResponsiveContainer>
          </ChartFrame>
          <Legend
            className="mt-2"
            items={[
              { label: "Active users", color: SERIES.primary },
              { label: "Paid users", color: SERIES.Mathematics },
              { label: "New signups", color: SERIES.Chemistry, dashed: true },
            ]}
          />
        </Card>
        <Card>
          <SectionTitle title="Revenue" description="Monthly recognised revenue, ₹ lakhs" />
          <ChartFrame summary={`Latest month revenue ₹${(revenue[revenue.length - 1].Subscriptions + revenue[revenue.length - 1].Institutions).toFixed(1)} lakhs.`}>
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={revenue} margin={{ top: 8, right: 8, left: 0, bottom: 0 }} barCategoryGap="28%">
                <CartesianGrid {...gridProps} />
                <XAxis dataKey="month" {...axisProps} />
                <YAxis {...axisProps} width={36} tickFormatter={(v: number) => `₹${v}L`} />
                <RTooltip content={<ChartTooltip formatter={(v) => `₹${v.toFixed(1)} L`} />} cursor={{ fill: "var(--surface-muted)" }} />
                <Bar dataKey="Subscriptions" stackId="r" fill={SERIES.primary} stroke="var(--surface)" strokeWidth={2} />
                <Bar dataKey="Institutions" stackId="r" fill={SERIES.Mathematics} stroke="var(--surface)" strokeWidth={2} radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </ChartFrame>
          <Legend
            className="mt-2"
            items={[
              { label: "Subscriptions", color: SERIES.primary },
              { label: "Institutions", color: SERIES.Mathematics },
            ]}
          />
        </Card>
      </div>

      <div className="mt-4 grid gap-4 xl:grid-cols-[1.4fr_1fr]">
        <Card>
          <SectionTitle title="Mock tests per day" description={range === "7d" ? "Last 7 days" : "Last 30 days"} />
          <ChartFrame summary="Daily mock tests submitted, with Sunday peaks." height={200}>
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={activity.map((d) => ({ ...d, label: fmtDate(d.date).replace(/ \d{4}$/, "") }))} margin={{ top: 8, right: 8, left: 0, bottom: 0 }}>
                <defs>
                  <linearGradient id="testsFill" x1="0" y1="0" x2="0" y2="1">
                    <stop offset="0%" stopColor="var(--chart-1)" stopOpacity={0.2} />
                    <stop offset="100%" stopColor="var(--chart-1)" stopOpacity={0} />
                  </linearGradient>
                </defs>
                <CartesianGrid {...gridProps} />
                <XAxis dataKey="label" {...axisProps} minTickGap={24} />
                <YAxis {...axisProps} width={40} tickFormatter={(v: number) => `${(v / 1000).toFixed(1)}k`} />
                <RTooltip content={<ChartTooltip />} cursor={{ stroke: "var(--border-strong)" }} />
                <Area type="monotone" dataKey="tests" name="Mock tests" stroke={SERIES.primary} strokeWidth={2} fill="url(#testsFill)" />
              </AreaChart>
            </ResponsiveContainer>
          </ChartFrame>
        </Card>
        <Card>
          <SectionTitle
            title="Support tickets"
            description={`${ticketTotal} tickets · ${RANGE_LABEL[range].toLowerCase()}`}
            action={
              <Link href="/admin/tickets" className="text-xs font-medium text-primary hover:underline">
                Open inbox
              </Link>
            }
          />
          <div className="flex h-3 overflow-hidden rounded-full" role="img" aria-label={ticketCounts.map((t) => `${t.status} ${t.count}`).join(", ")}>
            {ticketCounts.map((t, i) => (
              <div key={t.status} style={{ width: `${(t.count / ticketTotal) * 100}%`, background: ["var(--chart-1)", "var(--chart-2)", "var(--chart-3)", "var(--chart-muted)"][i] }} className="border-r-2 border-surface last:border-r-0" />
            ))}
          </div>
          <ul className="mt-4 grid grid-cols-2 gap-3">
            {ticketCounts.map((t, i) => (
              <li key={t.status} className="rounded-xl border border-border p-3">
                <p className="flex items-center gap-1.5 text-xs text-muted">
                  <span className="h-2 w-2 rounded-full" style={{ background: ["var(--chart-1)", "var(--chart-2)", "var(--chart-3)", "var(--chart-muted)"][i] }} />
                  {t.status}
                </p>
                <p className="mt-0.5 text-lg font-semibold tnum">{t.count}</p>
              </li>
            ))}
          </ul>
          <p className="mt-3 text-xs text-muted">
            {TICKETS.filter((t) => t.priority === "Urgent" && t.status !== "Resolved").length} urgent · {TICKETS.filter((t) => !t.assignee).length} unassigned
          </p>
        </Card>
      </div>

      <div className="mt-4 grid gap-4 xl:grid-cols-2">
        <Card className="p-0">
          <div className="p-5 pb-3">
            <SectionTitle
              className="mb-0"
              title="Recent signups"
              action={
                <Link href="/admin/users" className="text-xs font-medium text-primary hover:underline">
                  All users
                </Link>
              }
            />
          </div>
          <ul className="divide-y divide-border border-t border-border">
            {[...ADMIN_USERS]
              .sort((a, b) => b.joined.localeCompare(a.joined))
              .slice(0, 5)
              .map((u) => (
                <li key={u.id} className="flex items-center gap-3 px-5 py-3">
                  <Avatar name={u.name} />
                  <div className="min-w-0 flex-1">
                    <p className="truncate text-sm font-medium">{u.name}</p>
                    <p className="truncate text-xs text-muted">
                      {u.exam} · {u.city}
                    </p>
                  </div>
                  <Badge tone={u.plan === "Free" ? "neutral" : "primary"}>{u.plan}</Badge>
                  <span className="hidden w-20 text-right text-xs text-muted sm:block">{fmtDate(u.joined).replace(/ \d{4}$/, "")}</span>
                </li>
              ))}
          </ul>
        </Card>
        <Card className="p-0">
          <div className="p-5 pb-3">
            <SectionTitle
              className="mb-0"
              title="Recent payments"
              action={
                <Link href="/admin/payments" className="text-xs font-medium text-primary hover:underline">
                  All payments
                </Link>
              }
            />
          </div>
          <ul className="divide-y divide-border border-t border-border">
            {PAYMENTS.slice(0, 5).map((p) => (
              <li key={p.id} className="flex items-center gap-3 px-5 py-3">
                <div className="min-w-0 flex-1">
                  <p className="truncate text-sm font-medium">{p.user}</p>
                  <p className="truncate text-xs text-muted">
                    {p.invoice} · {p.method}
                  </p>
                </div>
                <StatusBadge status={p.status} />
                <span className="w-20 text-right text-sm font-semibold tnum">{inr(p.amount)}</span>
              </li>
            ))}
          </ul>
        </Card>
      </div>

      <div className="mt-4 grid gap-4 xl:grid-cols-[1.4fr_1fr]">
        <Card>
          <SectionTitle title="Moderation & review queue" description={`${queue.length} items need a decision`} action={<Link href="/admin/content" className="text-xs font-medium text-primary hover:underline">Open workflow</Link>} />
          {queue.length === 0 ? (
            <p className="flex items-center gap-2 rounded-xl bg-success-soft p-4 text-sm text-success">
              <CheckCircle2 className="h-4 w-4" /> Queue is clear. Nice work.
            </p>
          ) : (
            <ul className="space-y-2.5">
              {queue.map((c) => (
                <li key={c.id} className="flex flex-col gap-3 rounded-xl border border-border p-3.5 sm:flex-row sm:items-center">
                  <div className="min-w-0 flex-1">
                    <p className="truncate text-sm font-medium">{c.title}</p>
                    <p className="text-xs text-muted">
                      {c.type} · {c.exam} · by {c.author}
                    </p>
                    {c.flagged && <p className="mt-1 text-xs font-medium text-warning">⚑ {c.flagged}</p>}
                  </div>
                  <div className="flex gap-2">
                    <Button
                      size="sm"
                      variant="secondary"
                      onClick={() => {
                        setQueue((q) => q.filter((x) => x.id !== c.id));
                        toast({ tone: "warning", title: "Sent back to author", description: c.title });
                      }}
                    >
                      <XCircle className="h-3.5 w-3.5" /> Request changes
                    </Button>
                    <Button
                      size="sm"
                      onClick={() => {
                        setQueue((q) => q.filter((x) => x.id !== c.id));
                        toast({ title: "Approved & published", description: c.title });
                      }}
                    >
                      <CheckCircle2 className="h-3.5 w-3.5" /> Approve
                    </Button>
                  </div>
                </li>
              ))}
            </ul>
          )}
        </Card>
        <Card>
          <SectionTitle title="System activity" action={<Link href="/admin/audit-logs" className="text-xs font-medium text-primary hover:underline">Audit log</Link>} />
          <ol className="relative space-y-4 before:absolute before:bottom-1 before:left-[5px] before:top-1 before:w-px before:bg-border">
            {RECENT_ACTIVITY.map((a) => (
              <li key={a.id} className="relative flex gap-3 pl-0">
                <span className={cn("relative z-10 mt-1.5 h-[11px] w-[11px] shrink-0 rounded-full border-2 border-surface", a.tone === "danger" ? "bg-danger" : a.tone === "warning" ? "bg-warning" : a.tone === "success" ? "bg-success" : "bg-primary")} />
                <div className="min-w-0 flex-1">
                  <p className="text-sm">{a.text}</p>
                  <p className="text-xs text-muted">
                    {a.meta} · {a.time}
                  </p>
                </div>
              </li>
            ))}
          </ol>
          <Link href="/admin/reports" className="mt-5 flex items-center justify-between rounded-xl bg-surface-muted/70 px-3 py-2.5 text-sm font-medium hover:bg-surface-muted">
            View full reports <ArrowRight className="h-4 w-4" />
          </Link>
        </Card>
      </div>
    </>
  );
}
