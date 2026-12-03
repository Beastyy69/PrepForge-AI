"use client";

import { Ban, CheckCircle2, Download, Mail, MoreHorizontal, RotateCcw, ShieldCheck, UserPlus, Users } from "lucide-react";
import { useSearchParams } from "next/navigation";
import { useEffect, useState } from "react";
import {
  Avatar,
  Button,
  Card,
  Checkbox,
  ConfirmDialog,
  Dialog,
  Drawer,
  EmptyState,
  Field,
  Input,
  Menu,
  PageHeader,
  Pagination,
  SearchInput,
  Select,
  Table,
  Td,
  Tr,
  useToast,
} from "@/components/ui";
import { ADMIN_USERS, type AdminUser, PAYMENTS, type Plan, type UserStatus } from "@/lib/mock/admin";
import { AdminGate, BulkBar, downloadCsv, FilterSelect, fmtDate, inr, SortHeader, StatusBadge, useTable } from "./common";

const ROLES: AdminUser["role"][] = ["Student", "Educator", "Admin"];
const STATUSES: UserStatus[] = ["Active", "Invited", "Suspended", "Inactive"];
const PLANS: Plan[] = ["Free", "Pro Monthly", "Pro Annual", "Institution"];

export function UsersAdmin() {
  return (
    <AdminGate permission="users.manage">
      <UsersInner />
    </AdminGate>
  );
}

function UsersInner() {
  const params = useSearchParams();
  const toast = useToast();
  const [users, setUsers] = useState<AdminUser[]>(ADMIN_USERS);
  const [detail, setDetail] = useState<AdminUser | null>(null);
  const [invite, setInvite] = useState(false);
  const [bulkSuspend, setBulkSuspend] = useState(false);
  const t = useTable(users, { search: (u) => `${u.name} ${u.email} ${u.id} ${u.city}`, pageSize: 12, initialSort: { key: "joined", dir: "desc" } });

  useEffect(() => {
    const q = params.get("q");
    if (q) {
      t.setQuery(q);
      const u = ADMIN_USERS.find((x) => x.email === q);
      // eslint-disable-next-line react-hooks/set-state-in-effect -- open the user from a search deep link
      if (u) setDetail(u);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [params]);

  function update(ids: string[], patch: Partial<AdminUser>, message: string) {
    setUsers((all) => all.map((u) => (ids.includes(u.id) ? { ...u, ...patch } : u)));
    setDetail((d) => (d && ids.includes(d.id) ? { ...d, ...patch } : d));
    toast({ title: message });
  }

  const sel = [...t.selected];

  return (
    <>
      <PageHeader
        eyebrow="People"
        title="Users"
        description={`${users.length} accounts in this demo dataset · ${users.filter((u) => u.status === "Active").length} active`}
        actions={
          <>
            <Button
              variant="secondary"
              onClick={() => {
                downloadCsv("prepforge-users.csv", t.filtered.map(({ id, name, email, role, status, plan, subscription, exam, city, joined, lastActive }) => ({ id, name, email, role, status, plan, subscription, exam, city, joined, lastActive })));
                toast({ title: "Export ready", description: `${t.filtered.length} users · prepforge-users.csv` });
              }}
            >
              <Download className="h-4 w-4" /> Export
            </Button>
            <Button onClick={() => setInvite(true)}>
              <UserPlus className="h-4 w-4" /> Invite user
            </Button>
          </>
        }
      />

      <Card className="p-0">
        <div className="flex flex-col gap-3 border-b border-border p-4 xl:flex-row xl:items-center">
          <SearchInput value={t.query} onChange={t.setQuery} placeholder="Search name, email, ID or city" className="xl:w-80" />
          <div className="grid grid-cols-2 gap-2 sm:flex sm:flex-wrap">
            <FilterSelect label="Role" value={t.filters.role} onChange={(v) => t.setFilter("role", v)} options={["All", ...ROLES]} />
            <FilterSelect label="Status" value={t.filters.status} onChange={(v) => t.setFilter("status", v)} options={["All", ...STATUSES]} />
            <FilterSelect label="Plan" value={t.filters.plan} onChange={(v) => t.setFilter("plan", v)} options={["All", ...PLANS]} />
            <FilterSelect label="Subscription" value={t.filters.subscription} onChange={(v) => t.setFilter("subscription", v)} options={["All", "Active", "Trialing", "Past due", "Cancelled", "None"]} />
            <FilterSelect label="Exam" value={t.filters.exam} onChange={(v) => t.setFilter("exam", v)} options={["All", "JEE Main", "NEET UG", "CAT", "GATE CS", "UPSC CSE", "Placement"]} />
          </div>
          {(t.query || Object.values(t.filters).some((v) => v && v !== "All")) && (
            <Button variant="ghost" size="sm" onClick={t.clearFilters} className="xl:ml-auto">
              <RotateCcw className="h-3.5 w-3.5" /> Reset
            </Button>
          )}
        </div>
        {t.selected.size > 0 && (
          <div className="border-b border-border p-3">
            <BulkBar count={t.selected.size} onClear={t.clearSelection}>
              <Button size="xs" variant="secondary" onClick={() => { update(sel, { status: "Active" }, `${sel.length} users activated`); t.clearSelection(); }}>
                <CheckCircle2 className="h-3.5 w-3.5" /> Activate
              </Button>
              <Button size="xs" variant="secondary" onClick={() => setBulkSuspend(true)}>
                <Ban className="h-3.5 w-3.5" /> Suspend
              </Button>
              <Button size="xs" variant="secondary" onClick={() => toast({ title: `Email queued for ${sel.length} users`, description: "Uses the 'Study reminder' template." })}>
                <Mail className="h-3.5 w-3.5" /> Email
              </Button>
              <Button size="xs" variant="secondary" onClick={() => { downloadCsv("selected-users.csv", users.filter((u) => t.selected.has(u.id))); toast({ title: "Exported selected users" }); }}>
                <Download className="h-3.5 w-3.5" /> Export
              </Button>
            </BulkBar>
          </div>
        )}
        {t.filtered.length === 0 ? (
          <div className="p-6">
            <EmptyState icon={Users} title="No users match" action={<Button variant="secondary" onClick={t.clearFilters}>Reset filters</Button>} />
          </div>
        ) : (
          <Table>
            <thead>
              <tr>
                <th scope="col" className="w-10 border-b border-border bg-surface-muted/60 px-4 py-2.5">
                  <Checkbox checked={t.allOnPage} indeterminate={!t.allOnPage && t.someOnPage} onChange={t.toggleAllOnPage} label="Select all on page" srOnlyLabel />
                </th>
                <SortHeader<AdminUser> label="User" column="name" sort={t.sort} onSort={t.toggleSort} />
                <SortHeader<AdminUser> label="Role" column="role" sort={t.sort} onSort={t.toggleSort} />
                <SortHeader<AdminUser> label="Status" column="status" sort={t.sort} onSort={t.toggleSort} />
                <SortHeader<AdminUser> label="Plan" column="plan" sort={t.sort} onSort={t.toggleSort} />
                <SortHeader<AdminUser> label="Exam" column="exam" sort={t.sort} onSort={t.toggleSort} className="hidden lg:table-cell" />
                <SortHeader<AdminUser> label="Joined" column="joined" sort={t.sort} onSort={t.toggleSort} className="hidden md:table-cell" />
                <SortHeader<AdminUser> label="Last active" column="lastActive" sort={t.sort} onSort={t.toggleSort} className="hidden lg:table-cell" />
                <th className="border-b border-border bg-surface-muted/60 px-4 py-2.5">
                  <span className="sr-only">Actions</span>
                </th>
              </tr>
            </thead>
            <tbody>
              {t.pageRows.map((u) => (
                <Tr key={u.id} className="cursor-pointer" onClick={() => setDetail(u)}>
                  <Td onClick={(e) => e.stopPropagation()}>
                    <Checkbox checked={t.selected.has(u.id)} onChange={() => t.toggle(u.id)} label={`Select ${u.name}`} srOnlyLabel />
                  </Td>
                  <Td>
                    <div className="flex items-center gap-3">
                      <Avatar name={u.name} />
                      <div className="min-w-0">
                        <button type="button" className="block max-w-56 truncate text-left font-medium hover:underline" onClick={(e) => { e.stopPropagation(); setDetail(u); }}>
                          {u.name}
                        </button>
                        <p className="max-w-56 truncate text-xs text-muted">{u.email}</p>
                      </div>
                    </div>
                  </Td>
                  <Td>{u.role === "Admin" ? <span className="inline-flex items-center gap-1 text-sm"><ShieldCheck className="h-3.5 w-3.5 text-primary" />Admin</span> : u.role}</Td>
                  <Td><StatusBadge status={u.status} /></Td>
                  <Td>
                    <span className="whitespace-nowrap">{u.plan}</span>
                    {u.subscription !== "None" && <span className="block text-xs text-muted">{u.subscription}</span>}
                  </Td>
                  <Td className="hidden whitespace-nowrap lg:table-cell">{u.exam}</Td>
                  <Td className="hidden whitespace-nowrap text-muted md:table-cell">{fmtDate(u.joined)}</Td>
                  <Td className="hidden whitespace-nowrap text-muted lg:table-cell">{fmtDate(u.lastActive)}</Td>
                  <Td onClick={(e) => e.stopPropagation()} className="text-right">
                    <Menu
                      label={`Actions for ${u.name}`}
                      width="w-48"
                      trigger={(props) => (
                        <button {...props} type="button" className="grid h-8 w-8 place-items-center rounded-lg text-muted hover:bg-surface-muted">
                          <MoreHorizontal className="h-4 w-4" />
                        </button>
                      )}
                      items={[
                        { label: "View profile", onSelect: () => setDetail(u) },
                        { label: "Send password reset", onSelect: () => toast({ title: "Reset link sent", description: u.email }) },
                        u.status === "Suspended"
                          ? { label: "Reactivate", onSelect: () => update([u.id], { status: "Active" }, `${u.name} reactivated`) }
                          : { label: "Suspend", tone: "danger", onSelect: () => update([u.id], { status: "Suspended" }, `${u.name} suspended`) },
                      ]}
                    />
                  </Td>
                </Tr>
              ))}
            </tbody>
          </Table>
        )}
        <div className="border-t border-border p-4">
          <Pagination page={t.page} pageCount={t.pageCount} onChange={t.setPage} total={t.filtered.length} pageSize={t.pageSize} />
        </div>
      </Card>

      <UserDrawer user={detail} onClose={() => setDetail(null)} onUpdate={(patch, msg) => detail && update([detail.id], patch, msg)} />
      <InviteDialog
        open={invite}
        onClose={() => setInvite(false)}
        onInvite={(u) => {
          setUsers((all) => [u, ...all]);
          toast({ title: "Invitation sent", description: u.email });
        }}
      />
      <ConfirmDialog
        open={bulkSuspend}
        onClose={() => setBulkSuspend(false)}
        tone="danger"
        title={`Suspend ${sel.length} users?`}
        description="They'll be signed out immediately and can't log in until reactivated."
        confirmLabel="Suspend users"
        onConfirm={() => {
          update(sel, { status: "Suspended" }, `${sel.length} users suspended`);
          t.clearSelection();
        }}
      />
    </>
  );
}

function UserDrawer({ user, onClose, onUpdate }: { user: AdminUser | null; onClose: () => void; onUpdate: (patch: Partial<AdminUser>, msg: string) => void }) {
  const payments = user ? PAYMENTS.filter((p) => p.email === user.email).slice(0, 4) : [];
  return (
    <Drawer
      open={!!user}
      onClose={onClose}
      width="lg"
      title={user?.name ?? ""}
      description={user ? `${user.id} · joined ${fmtDate(user.joined)}` : undefined}
      footer={
        user && (
          <>
            {user.status === "Suspended" ? (
              <Button variant="secondary" onClick={() => onUpdate({ status: "Active" }, `${user.name} reactivated`)}>
                Reactivate
              </Button>
            ) : (
              <Button variant="danger" onClick={() => onUpdate({ status: "Suspended" }, `${user.name} suspended`)}>
                <Ban className="h-4 w-4" /> Suspend
              </Button>
            )}
            <Button onClick={onClose}>Done</Button>
          </>
        )
      }
    >
      {user && (
        <div className="space-y-6">
          <div className="flex items-center gap-4">
            <Avatar name={user.name} className="h-14 w-14 text-base" />
            <div className="min-w-0">
              <p className="truncate font-semibold">{user.email}</p>
              <p className="text-sm text-muted">
                {user.phone} · {user.city}
              </p>
              <div className="mt-1.5 flex gap-2">
                <StatusBadge status={user.status} />
                <StatusBadge status={user.subscription === "None" ? "Free" : user.subscription} />
              </div>
            </div>
          </div>
          <dl className="grid grid-cols-3 gap-3">
            {[
              ["Tests taken", user.testsTaken],
              ["Avg score", `${user.avgScore}%`],
              ["Target", user.exam],
            ].map(([l, v]) => (
              <div key={l as string} className="rounded-xl border border-border p-3">
                <dt className="text-xs text-muted">{l}</dt>
                <dd className="mt-0.5 truncate font-semibold tnum">{v}</dd>
              </div>
            ))}
          </dl>
          <section className="space-y-4">
            <h3 className="text-sm font-semibold">Access</h3>
            <div className="grid gap-4 sm:grid-cols-2">
              <Field label="Role" htmlFor="ud-role" hint="Admin grants access to this console.">
                <Select id="ud-role" value={user.role} onChange={(e) => onUpdate({ role: e.target.value as AdminUser["role"] }, `Role changed to ${e.target.value}`)}>
                  {ROLES.map((r) => (
                    <option key={r}>{r}</option>
                  ))}
                </Select>
              </Field>
              <Field label="Account status" htmlFor="ud-status">
                <Select id="ud-status" value={user.status} onChange={(e) => onUpdate({ status: e.target.value as UserStatus }, `Status set to ${e.target.value}`)}>
                  {STATUSES.map((s) => (
                    <option key={s}>{s}</option>
                  ))}
                </Select>
              </Field>
            </div>
          </section>
          <section className="space-y-4">
            <h3 className="text-sm font-semibold">Subscription</h3>
            <div className="grid gap-4 sm:grid-cols-2">
              <Field label="Plan" htmlFor="ud-plan">
                <Select
                  id="ud-plan"
                  value={user.plan}
                  onChange={(e) => onUpdate({ plan: e.target.value as Plan, subscription: e.target.value === "Free" ? "None" : "Active" }, `Plan changed to ${e.target.value}`)}
                >
                  {PLANS.map((p) => (
                    <option key={p}>{p}</option>
                  ))}
                </Select>
              </Field>
              <div>
                <p className="text-sm font-medium">Billing state</p>
                <p className="mt-2.5 text-sm text-muted">{user.subscription === "None" ? "No active subscription" : `${user.subscription} · renews ${fmtDate("2027-01-12")}`}</p>
              </div>
            </div>
            {payments.length > 0 && (
              <ul className="divide-y divide-border rounded-xl border border-border">
                {payments.map((p) => (
                  <li key={p.id} className="flex items-center gap-3 px-3 py-2.5 text-sm">
                    <span className="flex-1 font-mono text-xs">{p.invoice}</span>
                    <span className="text-muted">{fmtDate(p.date)}</span>
                    <StatusBadge status={p.status} />
                    <span className="w-20 text-right font-medium tnum">{inr(p.amount)}</span>
                  </li>
                ))}
              </ul>
            )}
          </section>
          <section>
            <h3 className="mb-3 text-sm font-semibold">Recent activity</h3>
            <ol className="space-y-3 text-sm">
              {[
                ["Completed JEE Main Full Mock 07", "9 days ago"],
                ["Practised Definite Integration (25 questions)", "11 days ago"],
                [`Upgraded to ${user.plan}`, fmtDate(user.joined)],
                ["Signed up via Google", fmtDate(user.joined)],
              ].map(([a, w]) => (
                <li key={a} className="flex justify-between gap-3">
                  <span>{a}</span>
                  <span className="shrink-0 text-xs text-muted">{w}</span>
                </li>
              ))}
            </ol>
          </section>
        </div>
      )}
    </Drawer>
  );
}

function InviteDialog({ open, onClose, onInvite }: { open: boolean; onClose: () => void; onInvite: (u: AdminUser) => void }) {
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [role, setRole] = useState<AdminUser["role"]>("Student");
  const [plan, setPlan] = useState<Plan>("Free");
  const [error, setError] = useState<string | null>(null);

  function submit(e?: React.FormEvent) {
    e?.preventDefault();
    if (name.trim().length < 2) return setError("Enter a name.");
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) return setError("Enter a valid email.");
    onInvite({
      id: `USR-${Date.now().toString().slice(-5)}`,
      name: name.trim(),
      email,
      role,
      status: "Invited",
      plan,
      subscription: plan === "Free" ? "None" : "Trialing",
      exam: "JEE Main",
      city: "—",
      joined: "2026-12-04",
      lastActive: "2026-12-04",
      testsTaken: 0,
      avgScore: 0,
      phone: "—",
    });
    setName("");
    setEmail("");
    setError(null);
    onClose();
  }

  return (
    <Dialog
      open={open}
      onClose={onClose}
      title="Invite a user"
      description="They'll receive an email to set a password."
      footer={
        <>
          <Button variant="secondary" onClick={onClose}>
            Cancel
          </Button>
          <Button onClick={() => submit()}>Send invite</Button>
        </>
      }
    >
      <form onSubmit={submit} className="grid gap-4 sm:grid-cols-2">
        <Field label="Full name" htmlFor="iv-name">
          <Input id="iv-name" value={name} onChange={(e) => setName(e.target.value)} data-autofocus />
        </Field>
        <Field label="Email" htmlFor="iv-email">
          <Input id="iv-email" type="email" value={email} onChange={(e) => setEmail(e.target.value)} />
        </Field>
        <Field label="Role" htmlFor="iv-role">
          <Select id="iv-role" value={role} onChange={(e) => setRole(e.target.value as AdminUser["role"])}>
            {ROLES.map((r) => (
              <option key={r}>{r}</option>
            ))}
          </Select>
        </Field>
        <Field label="Plan" htmlFor="iv-plan">
          <Select id="iv-plan" value={plan} onChange={(e) => setPlan(e.target.value as Plan)}>
            {PLANS.map((p) => (
              <option key={p}>{p}</option>
            ))}
          </Select>
        </Field>
        {error && <p className="text-sm text-danger sm:col-span-2">{error}</p>}
        <button type="submit" className="hidden" />
      </form>
    </Dialog>
  );
}
