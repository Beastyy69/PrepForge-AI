"use client";

import { ArrowLeft, Bell, CalendarClock, Inbox, Lock, Mail, Megaphone, MessageSquare, Plus, Send, Smartphone } from "lucide-react";
import { useSearchParams } from "next/navigation";
import { useEffect, useState } from "react";
import { Avatar, Badge, Button, Card, EmptyState, Field, Input, PageHeader, SearchInput, SegmentedControl, Select, Tabs, Textarea, useToast } from "@/components/ui";
import { AGENTS, type Announcement, ANNOUNCEMENTS, type Priority, type Ticket, TICKETS, type TicketStatus } from "@/lib/mock/admin";
import { useSession } from "@/lib/session";
import { cn } from "@/lib/utils";
import { AdminGate, FilterSelect, fmtDate, StatusBadge } from "./common";

/* --------------------------------- Tickets --------------------------------- */

const T_STATUSES: TicketStatus[] = ["Open", "Pending", "Resolved", "Closed"];
const PRIORITIES: Priority[] = ["Urgent", "High", "Normal", "Low"];
const MACROS = [
  { label: "Refund initiated", body: "We've initiated a refund to your original payment method. It usually reaches your account in 5–7 working days. Your invoice has been updated." },
  { label: "Content fix confirmed", body: "Thanks for flagging this — our content team has corrected the question and your mock test score has been recalculated." },
  { label: "Need more details", body: "Could you share your device, browser and a screenshot of what you see? That will help us reproduce the issue quickly." },
];

export function TicketsAdmin() {
  return (
    <AdminGate permission="support.handle">
      <TicketsInner />
    </AdminGate>
  );
}

function TicketsInner() {
  const params = useSearchParams();
  const toast = useToast();
  const { user } = useSession();
  const me = user?.name ?? "You";
  const [tickets, setTickets] = useState<Ticket[]>(TICKETS);
  const [view, setView] = useState<"Mine" | "Unassigned" | "All">("All");
  const [status, setStatus] = useState("All");
  const [query, setQuery] = useState("");
  const [activeId, setActiveId] = useState<string | null>(TICKETS[0].id);
  const [mobileOpen, setMobileOpen] = useState(false);
  const [mode, setMode] = useState<"reply" | "note">("reply");
  const [draft, setDraft] = useState("");

  useEffect(() => {
    const id = params.get("id");
    if (id && TICKETS.some((t) => t.id === id)) {
      // eslint-disable-next-line react-hooks/set-state-in-effect -- open the ticket from a search deep link
      setActiveId(id);
      setMobileOpen(true);
    }
  }, [params]);

  const list = tickets.filter(
    (t) =>
      (view === "All" || (view === "Mine" ? t.assignee === me || t.assignee === "Neha Kapoor" : !t.assignee)) &&
      (status === "All" || t.status === status) &&
      `${t.id} ${t.subject} ${t.requester} ${t.email}`.toLowerCase().includes(query.toLowerCase()),
  );
  const active = tickets.find((t) => t.id === activeId) ?? null;

  function patch(id: string, p: Partial<Ticket>, msg?: string) {
    setTickets((all) => all.map((t) => (t.id === id ? { ...t, ...p, updated: "just now" } : t)));
    if (msg) toast({ title: msg });
  }

  function send() {
    if (!active || !draft.trim()) return;
    const msg = { from: mode === "note" ? ("note" as const) : ("agent" as const), author: me, body: draft.trim(), time: "Just now" };
    patch(active.id, { messages: [...active.messages, msg], status: mode === "reply" && active.status === "Open" ? "Pending" : active.status, assignee: active.assignee ?? me });
    toast({ title: mode === "note" ? "Internal note added" : "Reply sent", description: mode === "reply" ? `Emailed to ${active.email}` : "Only visible to admins" });
    setDraft("");
  }

  return (
    <>
      <PageHeader eyebrow="Operations" title="Support tickets" description={`${tickets.filter((t) => t.status === "Open").length} open · median first reply 2h 10m`} />
      <Card className="grid min-h-[600px] overflow-hidden p-0 lg:grid-cols-[360px_1fr]">
        {/* Inbox list */}
        <div className={cn("flex min-h-0 flex-col border-border lg:border-r", mobileOpen && "hidden lg:flex")}>
          <div className="space-y-2 border-b border-border p-3">
            <SegmentedControl
              label="Inbox view"
              value={view}
              onChange={setView}
              options={[
                { value: "All", label: "All" },
                { value: "Mine", label: "Mine" },
                { value: "Unassigned", label: "Unassigned" },
              ]}
            />
            <div className="flex gap-2">
              <SearchInput value={query} onChange={setQuery} placeholder="Search tickets" className="flex-1" />
              <FilterSelect label="Status" value={status} onChange={setStatus} options={["All", ...T_STATUSES]} className="w-32" />
            </div>
          </div>
          <ul className="scroll-thin flex-1 overflow-y-auto" aria-label="Tickets">
            {list.map((t) => (
              <li key={t.id}>
                <button
                  type="button"
                  onClick={() => {
                    setActiveId(t.id);
                    setMobileOpen(true);
                  }}
                  aria-current={t.id === activeId ? "true" : undefined}
                  className={cn("w-full border-b border-border px-4 py-3 text-left transition-colors hover:bg-surface-muted/60", t.id === activeId && "bg-primary-soft/60")}
                >
                  <div className="flex items-center gap-2 text-xs text-muted">
                    <span className="font-mono">{t.id}</span>
                    <span>·</span>
                    <span>{t.category}</span>
                    <span className="ml-auto">{t.updated}</span>
                  </div>
                  <p className="mt-1 line-clamp-1 text-sm font-medium">{t.subject}</p>
                  <div className="mt-1.5 flex items-center gap-2">
                    <span className="truncate text-xs text-muted">{t.requester}</span>
                    <span className="ml-auto flex shrink-0 gap-1">
                      {(t.priority === "Urgent" || t.priority === "High") && <StatusBadge status={t.priority} />}
                      <StatusBadge status={t.status} />
                    </span>
                  </div>
                </button>
              </li>
            ))}
            {!list.length && (
              <li className="p-6">
                <EmptyState icon={Inbox} title="Inbox zero" >No tickets match these filters.</EmptyState>
              </li>
            )}
          </ul>
        </div>

        {/* Conversation */}
        <div className={cn("flex min-h-0 flex-col", !mobileOpen && "hidden lg:flex")}>
          {!active ? (
            <div className="grid flex-1 place-items-center p-6">
              <EmptyState icon={MessageSquare} title="Select a ticket" />
            </div>
          ) : (
            <>
              <div className="border-b border-border p-4">
                <button type="button" className="mb-2 inline-flex items-center gap-1 text-sm text-muted lg:hidden" onClick={() => setMobileOpen(false)}>
                  <ArrowLeft className="h-4 w-4" /> All tickets
                </button>
                <div className="flex flex-wrap items-start gap-3">
                  <div className="min-w-0 flex-1">
                    <h2 className="font-semibold">{active.subject}</h2>
                    <p className="text-sm text-muted">
                      {active.requester} · {active.email} · opened {fmtDate(active.created)}
                    </p>
                  </div>
                </div>
                <div className="mt-3 grid grid-cols-2 gap-2 sm:grid-cols-3">
                  <Select aria-label="Status" value={active.status} onChange={(e) => patch(active.id, { status: e.target.value as TicketStatus }, `Status → ${e.target.value}`)} className="h-9">
                    {T_STATUSES.map((s) => (
                      <option key={s}>{s}</option>
                    ))}
                  </Select>
                  <Select aria-label="Priority" value={active.priority} onChange={(e) => patch(active.id, { priority: e.target.value as Priority }, `Priority → ${e.target.value}`)} className="h-9">
                    {PRIORITIES.map((s) => (
                      <option key={s}>{s}</option>
                    ))}
                  </Select>
                  <Select
                    aria-label="Assignee"
                    value={active.assignee ?? ""}
                    onChange={(e) => patch(active.id, { assignee: e.target.value || null }, e.target.value ? `Assigned to ${e.target.value}` : "Unassigned")}
                    className="col-span-2 h-9 sm:col-span-1"
                  >
                    <option value="">Unassigned</option>
                    {[...new Set([me, ...AGENTS])].map((a) => (
                      <option key={a} value={a}>
                        {a}
                      </option>
                    ))}
                  </Select>
                </div>
              </div>

              <ol className="scroll-thin flex-1 space-y-4 overflow-y-auto bg-surface-muted/30 p-4" aria-label="Conversation">
                {active.messages.map((m, i) => (
                  <li key={i} className={cn("flex gap-3", m.from === "agent" && "flex-row-reverse")}>
                    <Avatar name={m.author} />
                    <div
                      className={cn(
                        "max-w-[80%] rounded-2xl px-4 py-2.5 text-sm",
                        m.from === "user" && "rounded-tl-sm border border-border bg-surface",
                        m.from === "agent" && "rounded-tr-sm bg-primary text-white",
                        m.from === "note" && "rounded-tl-sm border border-dashed border-warning/60 bg-warning-soft",
                      )}
                    >
                      <p className={cn("mb-1 flex items-center gap-1.5 text-xs", m.from === "agent" ? "text-white/75" : "text-muted")}>
                        {m.from === "note" && <Lock className="h-3 w-3" />}
                        {m.author} · {m.time}
                        {m.from === "note" && " · internal note"}
                      </p>
                      <p className="whitespace-pre-wrap">{m.body}</p>
                    </div>
                  </li>
                ))}
              </ol>

              <div className="border-t border-border p-3">
                <div className="mb-2 flex flex-wrap items-center gap-2">
                  <SegmentedControl
                    label="Message type"
                    value={mode}
                    onChange={setMode}
                    options={[
                      { value: "reply", label: "Reply" },
                      { value: "note", label: "Internal note" },
                    ]}
                  />
                  <Select aria-label="Insert saved reply" value="" onChange={(e) => e.target.value && setDraft(e.target.value)} className="h-9 w-auto sm:ml-auto">
                    <option value="">Saved replies…</option>
                    {MACROS.map((m) => (
                      <option key={m.label} value={m.body}>
                        {m.label}
                      </option>
                    ))}
                  </Select>
                </div>
                <Textarea
                  value={draft}
                  onChange={(e) => setDraft(e.target.value)}
                  onKeyDown={(e) => {
                    if (e.key === "Enter" && (e.metaKey || e.ctrlKey)) send();
                  }}
                  rows={3}
                  aria-label={mode === "note" ? "Internal note" : "Reply"}
                  placeholder={mode === "note" ? "Visible to admins only…" : `Reply to ${active.requester}…`}
                  className={cn("min-h-20", mode === "note" && "border-warning/50 bg-warning-soft/40")}
                />
                <div className="mt-2 flex items-center gap-2">
                  <p className="text-xs text-muted">Ctrl + Enter to send</p>
                  <Button variant="secondary" size="sm" className="ml-auto" onClick={() => patch(active.id, { status: "Resolved" }, `${active.id} resolved`)} disabled={active.status === "Resolved" || active.status === "Closed"}>
                    Resolve
                  </Button>
                  <Button size="sm" onClick={send} disabled={!draft.trim()}>
                    <Send className="h-3.5 w-3.5" /> {mode === "note" ? "Add note" : "Send reply"}
                  </Button>
                </div>
              </div>
            </>
          )}
        </div>
      </Card>
    </>
  );
}

/* ------------------------------ Announcements ------------------------------ */

const AUDIENCES = ["Everyone", "All students", "JEE Main · All plans", "NEET UG · All plans", "CAT · All plans", "Pro subscribers", "Free plan users", "Institution admins"];
const AUDIENCE_SIZE: Record<string, number> = { Everyone: 58214, "All students": 52140, "JEE Main · All plans": 18420, "NEET UG · All plans": 15210, "CAT · All plans": 6840, "Pro subscribers": 9126, "Free plan users": 49088, "Institution admins": 212 };
const CHANNELS = [
  { id: "In-app", icon: Bell },
  { id: "Email", icon: Mail },
  { id: "Push", icon: Smartphone },
] as const;

export function AnnouncementsAdmin() {
  return (
    <AdminGate permission="announcements.send">
      <AnnouncementsInner />
    </AdminGate>
  );
}

function AnnouncementsInner() {
  const toast = useToast();
  const [items, setItems] = useState<Announcement[]>(ANNOUNCEMENTS);
  const [filter, setFilter] = useState<"All" | Announcement["status"]>("All");
  const [composing, setComposing] = useState(false);
  const blank = { title: "", body: "", audience: "All students", channels: ["In-app"] as Announcement["channels"], when: "now" as "now" | "later", date: "2026-12-06T09:00", cta: "" };
  const [d, setD] = useState(blank);
  const [error, setError] = useState<string | null>(null);
  const list = items.filter((a) => filter === "All" || a.status === filter);

  function submit(status: Announcement["status"]) {
    if (!d.title.trim() || !d.body.trim()) return setError("Add a title and a message.");
    if (!d.channels.length) return setError("Choose at least one channel.");
    const a: Announcement = {
      id: `an-${Date.now()}`,
      title: d.title.trim(),
      body: d.body.trim(),
      audience: d.audience,
      channels: d.channels,
      status,
      date: status === "Scheduled" ? d.date.slice(0, 10) : "2026-12-04",
      reach: AUDIENCE_SIZE[d.audience] ?? 0,
    };
    setItems((all) => [a, ...all]);
    toast({ tone: "success", title: status === "Sent" ? "Announcement sent" : status === "Scheduled" ? "Announcement scheduled" : "Draft saved", description: `${a.audience} · ${a.reach.toLocaleString("en-IN")} recipients` });
    setD(blank);
    setError(null);
    setComposing(false);
  }

  return (
    <>
      <PageHeader
        eyebrow="Operations"
        title="Announcements"
        description="Reach students in-app, by email or push. Target by exam, plan or role."
        actions={
          !composing && (
            <Button onClick={() => setComposing(true)}>
              <Plus className="h-4 w-4" /> New announcement
            </Button>
          )
        }
      />

      {composing && (
        <Card className="mb-6 grid gap-6 lg:grid-cols-[1fr_340px]">
          <div className="space-y-4">
            <Field label="Title" htmlFor="an-title">
              <Input id="an-title" value={d.title} maxLength={80} onChange={(e) => setD({ ...d, title: e.target.value })} placeholder="e.g. JEE Main Full Mock 09 opens Sunday" autoFocus />
            </Field>
            <Field label="Message" htmlFor="an-body" hint={`${d.body.length}/280 · push shows the first 120 characters`}>
              <Textarea id="an-body" rows={4} maxLength={280} value={d.body} onChange={(e) => setD({ ...d, body: e.target.value })} />
            </Field>
            <div className="grid gap-4 sm:grid-cols-2">
              <Field label="Audience" htmlFor="an-aud" hint={`${(AUDIENCE_SIZE[d.audience] ?? 0).toLocaleString("en-IN")} recipients`}>
                <Select id="an-aud" value={d.audience} onChange={(e) => setD({ ...d, audience: e.target.value })}>
                  {AUDIENCES.map((a) => (
                    <option key={a}>{a}</option>
                  ))}
                </Select>
              </Field>
              <Field label="Button link (optional)" htmlFor="an-cta">
                <Input id="an-cta" value={d.cta} onChange={(e) => setD({ ...d, cta: e.target.value })} placeholder="/dashboard/mock-tests" />
              </Field>
            </div>
            <fieldset>
              <legend className="mb-1.5 text-sm font-medium">Channels</legend>
              <div className="flex flex-wrap gap-2">
                {CHANNELS.map(({ id, icon: Icon }) => {
                  const on = d.channels.includes(id);
                  return (
                    <button
                      key={id}
                      type="button"
                      aria-pressed={on}
                      onClick={() => setD({ ...d, channels: on ? d.channels.filter((c) => c !== id) : [...d.channels, id] })}
                      className={cn("inline-flex items-center gap-2 rounded-lg border px-3 py-2 text-sm", on ? "border-primary bg-primary-soft text-primary" : "border-border text-muted hover:border-primary/40")}
                    >
                      <Icon className="h-4 w-4" /> {id}
                    </button>
                  );
                })}
              </div>
            </fieldset>
            <div className="flex flex-wrap items-end gap-3">
              <div>
                <p className="mb-1.5 text-sm font-medium">Delivery</p>
                <SegmentedControl
                  label="Delivery"
                  value={d.when}
                  onChange={(v) => setD({ ...d, when: v })}
                  options={[
                    { value: "now", label: "Send now" },
                    { value: "later", label: "Schedule" },
                  ]}
                />
              </div>
              {d.when === "later" && <Input aria-label="Send at" type="datetime-local" value={d.date} onChange={(e) => setD({ ...d, date: e.target.value })} className="w-auto" />}
            </div>
            {error && <p className="text-sm text-danger">{error}</p>}
            <div className="flex flex-wrap gap-2 border-t border-border pt-4">
              <Button variant="ghost" onClick={() => { setComposing(false); setError(null); }}>
                Cancel
              </Button>
              <Button variant="secondary" className="ml-auto" onClick={() => submit("Draft")}>
                Save draft
              </Button>
              <Button onClick={() => submit(d.when === "now" ? "Sent" : "Scheduled")}>
                {d.when === "now" ? <Send className="h-4 w-4" /> : <CalendarClock className="h-4 w-4" />}
                {d.when === "now" ? "Send now" : "Schedule"}
              </Button>
            </div>
          </div>
          <div>
            <p className="mb-2 text-sm font-medium">Preview</p>
            <div className="space-y-3">
              {d.channels.includes("Push") && (
                <div className="rounded-2xl bg-navy-900 p-3 text-white">
                  <p className="flex items-center gap-1.5 text-[11px] text-white/60">
                    {/* eslint-disable-next-line @next/next/no-img-element -- brand artwork */}
                    <img src="/brand/mark-white.png" alt="" className="h-3 w-3" /> PrepForge AI · now
                  </p>
                  <p className="mt-1 text-sm font-semibold">{d.title || "Announcement title"}</p>
                  <p className="text-xs text-white/75">{(d.body || "Your message preview appears here.").slice(0, 120)}</p>
                </div>
              )}
              {d.channels.includes("In-app") && (
                <div className="rounded-xl border border-border bg-surface p-3 shadow-card">
                  <p className="flex items-center gap-1.5 text-xs font-medium text-primary">
                    <Megaphone className="h-3.5 w-3.5" /> Announcement
                  </p>
                  <p className="mt-1 text-sm font-semibold">{d.title || "Announcement title"}</p>
                  <p className="mt-0.5 text-sm text-muted">{d.body || "Your message preview appears here."}</p>
                  {d.cta && <span className="mt-2 inline-block text-sm font-medium text-primary">Open →</span>}
                </div>
              )}
              {d.channels.includes("Email") && (
                <div className="rounded-xl border border-border bg-surface text-sm">
                  <p className="border-b border-border px-3 py-2 text-xs text-muted">Subject: {d.title || "Announcement title"}</p>
                  <p className="p-3 text-muted">Hi Aarav,<br />{d.body || "Your message preview appears here."}</p>
                </div>
              )}
            </div>
          </div>
        </Card>
      )}

      <Tabs
        label="Filter announcements"
        variant="pill"
        value={filter}
        onChange={setFilter}
        className="mb-4"
        items={(["All", "Sent", "Scheduled", "Draft"] as const).map((s) => ({ value: s, label: s, count: s === "All" ? items.length : items.filter((a) => a.status === s).length }))}
      />
      {list.length === 0 ? (
        <EmptyState icon={Megaphone} title="Nothing here yet" />
      ) : (
        <div className="space-y-3">
          {list.map((a) => (
            <Card key={a.id} className="flex flex-col gap-3 sm:flex-row sm:items-center">
              <div className="min-w-0 flex-1">
                <div className="flex flex-wrap items-center gap-2">
                  <StatusBadge status={a.status} />
                  <span className="text-xs text-muted">
                    {a.status === "Sent" ? "Sent" : a.status === "Scheduled" ? "Sends" : "Planned"} {fmtDate(a.date)}
                  </span>
                </div>
                <p className="mt-1.5 font-medium">{a.title}</p>
                <p className="text-sm text-muted">{a.body}</p>
                <div className="mt-2 flex flex-wrap gap-1.5">
                  <Badge tone="outline">{a.audience}</Badge>
                  {a.channels.map((c) => (
                    <Badge key={c}>{c}</Badge>
                  ))}
                </div>
              </div>
              <div className="flex shrink-0 items-center gap-4 sm:flex-col sm:items-end sm:gap-1">
                <p className="text-sm tnum">
                  <span className="font-semibold">{a.reach.toLocaleString("en-IN")}</span> <span className="text-muted">recipients</span>
                </p>
                {a.openRate != null && <p className="text-sm text-muted tnum">{a.openRate}% opened</p>}
                {a.status !== "Sent" && (
                  <Button
                    size="xs"
                    variant="secondary"
                    onClick={() => {
                      setItems((all) => all.map((x) => (x.id === a.id ? { ...x, status: "Sent", date: "2026-12-04" } : x)));
                      toast({ title: "Announcement sent", description: a.title });
                    }}
                  >
                    <Send className="h-3.5 w-3.5" /> Send now
                  </Button>
                )}
              </div>
            </Card>
          ))}
        </div>
      )}
    </>
  );
}
