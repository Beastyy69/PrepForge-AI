"use client";

import { Check, Download, KeyRound, Lock, Plug, RotateCcw, Save, ScrollText, ShieldAlert } from "lucide-react";
import { useState } from "react";
import {
  Badge,
  Button,
  Card,
  Drawer,
  EmptyState,
  Field,
  Input,
  PageHeader,
  Pagination,
  SearchInput,
  SectionTitle,
  Select,
  Switch,
  Table,
  Tabs,
  Td,
  Textarea,
  Th,
  Tr,
  useToast,
} from "@/components/ui";
import { AUDIT_ACTIONS, type AuditLog, AUDIT_LOGS, PERMISSION_GROUPS, ROLE_MEMBERS } from "@/lib/mock/admin";
import { ADMIN_ROLE_LABELS, type AdminRole, type Permission, ROLE_PERMISSIONS } from "@/lib/session";
import { cn } from "@/lib/utils";
import { AdminGate, downloadCsv, FilterSelect, fmtDate, useTable } from "./common";

/* ---------------------------- Roles & permissions ---------------------------- */

const ROLES = Object.keys(ADMIN_ROLE_LABELS) as AdminRole[];

export function RolesAdmin() {
  return (
    <AdminGate permission="roles.manage">
      <RolesInner />
    </AdminGate>
  );
}

function RolesInner() {
  const toast = useToast();
  const initial = () => Object.fromEntries(ROLES.map((r) => [r, new Set(ROLE_PERMISSIONS[r])])) as Record<AdminRole, Set<Permission>>;
  const [matrix, setMatrix] = useState(initial);
  const [dirty, setDirty] = useState(false);

  function toggle(role: AdminRole, p: Permission) {
    if (role === "super_admin") return;
    setMatrix((m) => {
      const next = new Set(m[role]);
      if (next.has(p)) next.delete(p);
      else next.add(p);
      return { ...m, [role]: next };
    });
    setDirty(true);
  }

  return (
    <>
      <PageHeader
        eyebrow="People"
        title="Roles & permissions"
        description="Admins get exactly the access their role needs. Super admin always has every permission."
        actions={
          <>
            <Button variant="secondary" disabled={!dirty} onClick={() => { setMatrix(initial()); setDirty(false); }}>
              <RotateCcw className="h-4 w-4" /> Reset
            </Button>
            <Button disabled={!dirty} onClick={() => { setDirty(false); toast({ tone: "success", title: "Permissions saved", description: "Recorded in the audit log. Demo role switching keeps the defaults." }); }}>
              <Save className="h-4 w-4" /> Save matrix
            </Button>
          </>
        }
      />
      <div className="mb-4 grid grid-cols-2 gap-3 lg:grid-cols-4">
        {ROLES.map((r) => (
          <Card key={r} className="p-4">
            <p className="flex items-center gap-1.5 text-sm font-medium">
              <KeyRound className="h-4 w-4 text-primary" /> {ADMIN_ROLE_LABELS[r]}
            </p>
            <p className="mt-2 text-xs text-muted tnum">
              {ROLE_MEMBERS[r]} members · {matrix[r].size} permissions
            </p>
          </Card>
        ))}
      </div>
      <Card className="p-0">
        <Table>
          <thead>
            <tr>
              <Th className="min-w-64">Permission</Th>
              {ROLES.map((r) => (
                <Th key={r} className="text-center">
                  {ADMIN_ROLE_LABELS[r]}
                </Th>
              ))}
            </tr>
          </thead>
          <tbody>
            {PERMISSION_GROUPS.map((g) => (
              <PermissionGroup key={g.group} group={g} matrix={matrix} onToggle={toggle} />
            ))}
          </tbody>
        </Table>
      </Card>
      <p className="mt-3 flex items-center gap-1.5 text-xs text-muted">
        <Lock className="h-3.5 w-3.5" /> Super admin permissions are locked so the platform always has an owner.
      </p>
    </>
  );
}

function PermissionGroup({ group, matrix, onToggle }: { group: (typeof PERMISSION_GROUPS)[number]; matrix: Record<AdminRole, Set<Permission>>; onToggle: (r: AdminRole, p: Permission) => void }) {
  return (
    <>
      <tr>
        <td colSpan={ROLES.length + 1} className="border-b border-border bg-surface-muted/40 px-4 py-2 text-xs font-semibold uppercase tracking-wider text-muted">
          {group.group}
        </td>
      </tr>
      {group.items.map((p) => (
        <Tr key={p.key}>
          <Td>
            <p className="font-medium">{p.label}</p>
            <p className="text-xs text-muted">{p.description}</p>
          </Td>
          {ROLES.map((r) => {
            const on = matrix[r].has(p.key);
            const locked = r === "super_admin";
            return (
              <Td key={r} className="text-center">
                <button
                  type="button"
                  role="checkbox"
                  aria-checked={on}
                  aria-label={`${ADMIN_ROLE_LABELS[r]}: ${p.label}`}
                  disabled={locked}
                  onClick={() => onToggle(r, p.key)}
                  className={cn(
                    "mx-auto grid h-6 w-6 place-items-center rounded-md border transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring",
                    on ? "border-primary bg-primary text-white" : "border-border-strong bg-surface hover:border-primary",
                    locked && "cursor-not-allowed opacity-60",
                  )}
                >
                  {on && <Check className="h-3.5 w-3.5" strokeWidth={3} />}
                </button>
              </Td>
            );
          })}
        </Tr>
      ))}
    </>
  );
}

/* -------------------------------- Audit logs -------------------------------- */

export function AuditLogsAdmin() {
  return (
    <AdminGate permission="audit.view">
      <AuditInner />
    </AdminGate>
  );
}

function AuditInner() {
  const toast = useToast();
  const [detail, setDetail] = useState<AuditLog | null>(null);
  const t = useTable(AUDIT_LOGS, { search: (l) => `${l.actor} ${l.action} ${l.target} ${l.ip} ${l.id}`, pageSize: 15, initialSort: { key: "timestamp", dir: "desc" } });
  const actors = [...new Set(AUDIT_LOGS.map((l) => l.actor))];

  return (
    <>
      <PageHeader
        eyebrow="Operations"
        title="Audit logs"
        description="Immutable record of admin and system actions. Retained for 400 days."
        actions={
          <Button
            variant="secondary"
            onClick={() => {
              downloadCsv("audit-log.csv", t.filtered);
              toast({ title: "Export ready", description: `${t.filtered.length} events` });
            }}
          >
            <Download className="h-4 w-4" /> Export
          </Button>
        }
      />
      <Card className="p-0">
        <div className="flex flex-col gap-3 border-b border-border p-4 xl:flex-row xl:items-center">
          <SearchInput value={t.query} onChange={t.setQuery} placeholder="Search actor, target, IP" className="xl:w-80" />
          <div className="grid grid-cols-2 gap-2 sm:flex">
            <FilterSelect label="Actor" value={t.filters.actor} onChange={(v) => t.setFilter("actor", v)} options={["All", ...actors]} />
            <FilterSelect label="Action" value={t.filters.action} onChange={(v) => t.setFilter("action", v)} options={["All", ...AUDIT_ACTIONS]} />
            <FilterSelect label="Severity" value={t.filters.severity} onChange={(v) => t.setFilter("severity", v)} options={["All", "info", "warning", "critical"]} />
          </div>
          {(t.query || Object.values(t.filters).some((v) => v && v !== "All")) && (
            <Button variant="ghost" size="sm" onClick={t.clearFilters} className="xl:ml-auto">
              <RotateCcw className="h-3.5 w-3.5" /> Reset
            </Button>
          )}
        </div>
        {t.filtered.length === 0 ? (
          <div className="p-6">
            <EmptyState icon={ScrollText} title="No events match" />
          </div>
        ) : (
          <Table>
            <thead>
              <tr>
                <Th>Time</Th>
                <Th>Actor</Th>
                <Th>Action</Th>
                <Th className="hidden md:table-cell">Target</Th>
                <Th className="hidden lg:table-cell">IP address</Th>
              </tr>
            </thead>
            <tbody>
              {t.pageRows.map((l) => (
                <Tr key={l.id} className="cursor-pointer" onClick={() => setDetail(l)}>
                  <Td className="whitespace-nowrap text-muted tnum">{fmtDate(l.timestamp, true)}</Td>
                  <Td className="whitespace-nowrap">
                    <p className="font-medium">{l.actor}</p>
                    <p className="text-xs text-muted">{l.actorRole}</p>
                  </Td>
                  <Td>
                    <button type="button" onClick={(e) => { e.stopPropagation(); setDetail(l); }} className="flex items-center gap-2 text-left">
                      <Severity s={l.severity} />
                      <code className="rounded bg-surface-muted px-1.5 py-0.5 text-xs">{l.action}</code>
                    </button>
                  </Td>
                  <Td className="hidden max-w-xs truncate md:table-cell">{l.target}</Td>
                  <Td className="hidden font-mono text-xs text-muted lg:table-cell">{l.ip}</Td>
                </Tr>
              ))}
            </tbody>
          </Table>
        )}
        <div className="border-t border-border p-4">
          <Pagination page={t.page} pageCount={t.pageCount} onChange={t.setPage} total={t.filtered.length} pageSize={t.pageSize} />
        </div>
      </Card>
      <Drawer open={!!detail} onClose={() => setDetail(null)} title="Event details" description={detail?.id}>
        {detail && (
          <dl className="space-y-4 text-sm">
            {(
              [
                ["Action", <code key="a" className="rounded bg-surface-muted px-1.5 py-0.5 text-xs">{detail.action}</code>],
                ["Severity", <span key="s" className="inline-flex items-center gap-2 capitalize"><Severity s={detail.severity} /> {detail.severity}</span>],
                ["Actor", `${detail.actor} (${detail.actorRole})`],
                ["Target", detail.target],
                ["Timestamp", new Date(detail.timestamp).toLocaleString("en-IN", { dateStyle: "medium", timeStyle: "medium" })],
                ["IP address", <span key="i" className="font-mono">{detail.ip}</span>],
                ["User agent", "Chrome 131 · Windows 11"],
              ] as [string, React.ReactNode][]
            ).map(([k, v]) => (
              <div key={k} className="grid grid-cols-[110px_1fr] gap-3">
                <dt className="text-muted">{k}</dt>
                <dd>{v}</dd>
              </div>
            ))}
            <div>
              <dt className="mb-1.5 text-muted">Raw event</dt>
              <dd>
                <pre className="scroll-thin overflow-x-auto rounded-lg bg-navy-950 p-3 text-xs text-white/85">{JSON.stringify(detail, null, 2)}</pre>
              </dd>
            </div>
          </dl>
        )}
      </Drawer>
    </>
  );
}

function Severity({ s }: { s: AuditLog["severity"] }) {
  return (
    <span
      title={s}
      aria-label={`Severity ${s}`}
      className={cn("inline-block h-2 w-2 shrink-0 rounded-full", s === "critical" ? "bg-danger" : s === "warning" ? "bg-warning" : "bg-border-strong")}
    />
  );
}

/* --------------------------------- Settings --------------------------------- */

const TEMPLATES = {
  Welcome: { subject: "Welcome to PrepForge AI, {first_name}", body: "Hi {first_name},\n\nYour {exam} study plan is ready. Start with today's 25-minute diagnostic so we can personalise your practice.\n\n→ {dashboard_link}\n\nTeam PrepForge" },
  "Study reminder": { subject: "{first_name}, 3 tasks left in today's plan", body: "You're on a {streak}-day streak. Finish today's revision block to keep it going.\n\n→ {plan_link}" },
  "Payment receipt": { subject: "Receipt for {invoice_number}", body: "Thanks for your payment of {amount} for {plan}. Your invoice is attached.\n\nGSTIN: {gstin}" },
  "Mock test results": { subject: "Your {test_name} results are in", body: "You scored {score}/{total} (percentile {percentile}). Your weakest topic was {weak_topic} — we've added it to your revision plan." },
};

const INTEGRATIONS = [
  { id: "razorpay", name: "Razorpay", desc: "UPI, cards and net banking payments", connected: true },
  { id: "ses", name: "Amazon SES", desc: "Transactional email delivery", connected: true },
  { id: "fcm", name: "Firebase Cloud Messaging", desc: "Android and web push notifications", connected: true },
  { id: "ga", name: "Google Analytics 4", desc: "Marketing site analytics", connected: false },
  { id: "slack", name: "Slack", desc: "Alerts for urgent tickets and failed payments", connected: false },
  { id: "msg91", name: "MSG91", desc: "OTP and SMS reminders", connected: false },
];

export function SettingsAdmin() {
  return (
    <AdminGate permission="settings.manage">
      <SettingsInner />
    </AdminGate>
  );
}

function SettingsInner() {
  const toast = useToast();
  const [tab, setTab] = useState<"branding" | "email" | "integrations" | "rules" | "ai">("branding");
  const [brand, setBrand] = useState({ name: "PrepForge AI", support: "support@prepforge.ai", primary: "#3559F5", accent: "#C9F65B", footer: "© 2026 PrepForge Learning Pvt. Ltd." });
  const [tpl, setTpl] = useState<keyof typeof TEMPLATES>("Welcome");
  const [templates, setTemplates] = useState(TEMPLATES);
  const [integrations, setIntegrations] = useState(INTEGRATIONS);
  const [rules, setRules] = useState({ devices: 2, trialDays: 7, maxAttempts: 3, signup: true, emailVerify: true, maintenance: false, leaderboard: true });
  const [ai, setAi] = useState({ freeDaily: 25, proDaily: 300, monthlyBudget: 800000, hardStop: true, alertAt: 80 });

  const save = (what: string) => toast({ tone: "success", title: `${what} saved`, description: "Recorded as settings.updated in the audit log." });

  return (
    <>
      <PageHeader eyebrow="Operations" title="Settings" description="Platform-wide configuration. Changes apply to every student and admin." />
      <Card className="p-0">
        <div className="scroll-thin overflow-x-auto border-b border-border px-4 pt-2">
          <Tabs
            label="Settings sections"
            value={tab}
            onChange={setTab}
            items={[
              { value: "branding", label: "Branding" },
              { value: "email", label: "Email templates" },
              { value: "integrations", label: "Integrations" },
              { value: "rules", label: "Platform rules" },
              { value: "ai", label: "AI limits" },
            ]}
          />
        </div>
        <div className="p-5">
          {tab === "branding" && (
            <div className="grid gap-6 lg:grid-cols-[1fr_320px]">
              <div className="grid gap-4 sm:grid-cols-2">
                <Field label="Product name" htmlFor="b-name">
                  <Input id="b-name" value={brand.name} onChange={(e) => setBrand({ ...brand, name: e.target.value })} />
                </Field>
                <Field label="Support email" htmlFor="b-support">
                  <Input id="b-support" type="email" value={brand.support} onChange={(e) => setBrand({ ...brand, support: e.target.value })} />
                </Field>
                <Field label="Primary colour" htmlFor="b-primary" hint="Used for buttons and links">
                  <div className="flex gap-2">
                    <input type="color" aria-label="Pick primary colour" value={brand.primary} onChange={(e) => setBrand({ ...brand, primary: e.target.value.toUpperCase() })} className="h-10 w-12 cursor-pointer rounded-lg border border-border bg-surface p-1" />
                    <Input id="b-primary" value={brand.primary} onChange={(e) => setBrand({ ...brand, primary: e.target.value })} className="font-mono" />
                  </div>
                </Field>
                <Field label="Accent colour" htmlFor="b-accent" hint="Used sparingly for highlights">
                  <div className="flex gap-2">
                    <input type="color" aria-label="Pick accent colour" value={brand.accent} onChange={(e) => setBrand({ ...brand, accent: e.target.value.toUpperCase() })} className="h-10 w-12 cursor-pointer rounded-lg border border-border bg-surface p-1" />
                    <Input id="b-accent" value={brand.accent} onChange={(e) => setBrand({ ...brand, accent: e.target.value })} className="font-mono" />
                  </div>
                </Field>
                <div className="sm:col-span-2">
                  <Field label="Email footer" htmlFor="b-footer">
                    <Input id="b-footer" value={brand.footer} onChange={(e) => setBrand({ ...brand, footer: e.target.value })} />
                  </Field>
                </div>
                <div className="sm:col-span-2">
                  <Button onClick={() => save("Branding")}>
                    <Save className="h-4 w-4" /> Save branding
                  </Button>
                </div>
              </div>
              <div className="space-y-3">
                <p className="text-sm font-medium">Logo assets</p>
                <div className="grid place-items-center rounded-xl border border-border bg-white p-5">
                  {/* eslint-disable-next-line @next/next/no-img-element -- brand artwork */}
                  <img src="/brand/logo-primary.png" alt="PrepForge AI primary logo" className="h-8 w-auto" />
                </div>
                <div className="grid place-items-center rounded-xl bg-navy-950 p-5">
                  {/* eslint-disable-next-line @next/next/no-img-element -- brand artwork */}
                  <img src="/brand/logo-white.png" alt="PrepForge AI white logo" className="h-8 w-auto" />
                </div>
                <p className="text-xs text-muted">Logo artwork is managed by the brand team and can&apos;t be edited here.</p>
              </div>
            </div>
          )}

          {tab === "email" && (
            <div className="grid gap-6 lg:grid-cols-[220px_1fr]">
              <ul className="space-y-1" aria-label="Templates">
                {(Object.keys(templates) as (keyof typeof TEMPLATES)[]).map((k) => (
                  <li key={k}>
                    <button
                      type="button"
                      onClick={() => setTpl(k)}
                      aria-current={tpl === k ? "true" : undefined}
                      className={cn("w-full rounded-lg px-3 py-2 text-left text-sm", tpl === k ? "bg-primary-soft font-medium text-primary" : "hover:bg-surface-muted")}
                    >
                      {k}
                    </button>
                  </li>
                ))}
              </ul>
              <div className="space-y-4">
                <Field label="Subject" htmlFor="t-subj">
                  <Input id="t-subj" value={templates[tpl].subject} onChange={(e) => setTemplates({ ...templates, [tpl]: { ...templates[tpl], subject: e.target.value } })} />
                </Field>
                <Field label="Body" htmlFor="t-body" hint="Variables in {curly_braces} are filled per recipient.">
                  <Textarea id="t-body" rows={8} value={templates[tpl].body} onChange={(e) => setTemplates({ ...templates, [tpl]: { ...templates[tpl], body: e.target.value } })} className="font-mono text-[13px]" />
                </Field>
                <div className="flex flex-wrap gap-2">
                  <Button onClick={() => save(`“${tpl}” template`)}>
                    <Save className="h-4 w-4" /> Save template
                  </Button>
                  <Button variant="secondary" onClick={() => toast({ title: "Test email sent", description: `“${tpl}” sent to your admin inbox` })}>
                    Send test email
                  </Button>
                  <Button variant="ghost" onClick={() => setTemplates({ ...templates, [tpl]: TEMPLATES[tpl] })}>
                    Revert
                  </Button>
                </div>
              </div>
            </div>
          )}

          {tab === "integrations" && (
            <ul className="grid gap-3 md:grid-cols-2">
              {integrations.map((i) => (
                <li key={i.id} className="flex items-start gap-3 rounded-xl border border-border p-4">
                  <span className="grid h-10 w-10 shrink-0 place-items-center rounded-lg bg-surface-muted">
                    <Plug className="h-5 w-5 text-muted" />
                  </span>
                  <div className="min-w-0 flex-1">
                    <p className="flex items-center gap-2 font-medium">
                      {i.name} {i.connected && <Badge tone="success">Connected</Badge>}
                    </p>
                    <p className="text-sm text-muted">{i.desc}</p>
                  </div>
                  <Button
                    size="sm"
                    variant={i.connected ? "secondary" : "primary"}
                    onClick={() => {
                      setIntegrations((all) => all.map((x) => (x.id === i.id ? { ...x, connected: !x.connected } : x)));
                      toast({ title: i.connected ? `${i.name} disconnected` : `${i.name} connected`, description: i.connected ? undefined : "Demo mode — no credentials were stored." });
                    }}
                  >
                    {i.connected ? "Disconnect" : "Connect"}
                  </Button>
                </li>
              ))}
            </ul>
          )}

          {tab === "rules" && (
            <div className="grid gap-8 lg:grid-cols-2">
              <div className="space-y-4">
                <SectionTitle title="Accounts" />
                <Switch label="Allow new sign-ups" checked={rules.signup} onChange={(v) => setRules({ ...rules, signup: v })} />
                <Switch label="Require email verification" description="Students verify before taking a mock test." checked={rules.emailVerify} onChange={(v) => setRules({ ...rules, emailVerify: v })} />
                <Switch label="Show all-India leaderboard" checked={rules.leaderboard} onChange={(v) => setRules({ ...rules, leaderboard: v })} />
                <Field label="Max concurrent devices per account" htmlFor="r-dev">
                  <Input id="r-dev" type="number" min={1} max={5} value={rules.devices} onChange={(e) => setRules({ ...rules, devices: Number(e.target.value) })} className="w-28" />
                </Field>
              </div>
              <div className="space-y-4">
                <SectionTitle title="Tests & billing" />
                <Field label="Pro trial length (days)" htmlFor="r-trial">
                  <Input id="r-trial" type="number" min={0} value={rules.trialDays} onChange={(e) => setRules({ ...rules, trialDays: Number(e.target.value) })} className="w-28" />
                </Field>
                <Field label="Max re-attempts per mock test" htmlFor="r-att">
                  <Select id="r-att" value={rules.maxAttempts} onChange={(e) => setRules({ ...rules, maxAttempts: Number(e.target.value) })} className="w-40">
                    {[1, 2, 3, 5].map((n) => (
                      <option key={n} value={n}>
                        {n}
                      </option>
                    ))}
                  </Select>
                </Field>
                <div className={cn("rounded-xl border p-4", rules.maintenance ? "border-danger/40 bg-danger-soft" : "border-border")}>
                  <Switch label="Maintenance mode" description="Students see a maintenance page; admins can still sign in." checked={rules.maintenance} onChange={(v) => setRules({ ...rules, maintenance: v })} />
                  {rules.maintenance && (
                    <p className="mt-2 flex items-center gap-1.5 text-xs text-danger">
                      <ShieldAlert className="h-3.5 w-3.5" /> Students are locked out while this is on.
                    </p>
                  )}
                </div>
              </div>
              <div className="lg:col-span-2">
                <Button onClick={() => save("Platform rules")}>
                  <Save className="h-4 w-4" /> Save rules
                </Button>
              </div>
            </div>
          )}

          {tab === "ai" && (
            <div className="grid max-w-3xl gap-4 sm:grid-cols-2">
              <Field label="Free plan: AI messages per day" htmlFor="ai-free">
                <Input id="ai-free" type="number" min={0} value={ai.freeDaily} onChange={(e) => setAi({ ...ai, freeDaily: Number(e.target.value) })} />
              </Field>
              <Field label="Pro plans: AI messages per day" htmlFor="ai-pro">
                <Input id="ai-pro" type="number" min={0} value={ai.proDaily} onChange={(e) => setAi({ ...ai, proDaily: Number(e.target.value) })} />
              </Field>
              <Field label="Monthly AI budget (₹)" htmlFor="ai-budget">
                <Input id="ai-budget" type="number" min={0} step={10000} value={ai.monthlyBudget} onChange={(e) => setAi({ ...ai, monthlyBudget: Number(e.target.value) })} />
              </Field>
              <Field label="Alert at (% of budget)" htmlFor="ai-alert">
                <Input id="ai-alert" type="number" min={10} max={100} value={ai.alertAt} onChange={(e) => setAi({ ...ai, alertAt: Number(e.target.value) })} />
              </Field>
              <div className="sm:col-span-2">
                <Switch label="Hard stop when the budget is reached" description="Falls back to authored explanations only. Tutor chat shows a friendly limit message." checked={ai.hardStop} onChange={(v) => setAi({ ...ai, hardStop: v })} />
              </div>
              <div className="sm:col-span-2">
                <Button onClick={() => save("AI limits")}>
                  <Save className="h-4 w-4" /> Save AI limits
                </Button>
                <p className="mt-2 text-xs text-muted">Model routing and prompts live in AI Configuration.</p>
              </div>
            </div>
          )}
        </div>
      </Card>
    </>
  );
}
