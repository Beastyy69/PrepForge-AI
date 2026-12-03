"use client";

import { useState } from "react";
import { Alert, Badge, Button, Card, CardTitle, Input, LoadState, Select } from "@/components/ui";
import { api, errorMessage } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { useApi } from "@/lib/use-api";
import { formatDate } from "@/lib/utils";

type AdminUser = {
  id: number; email: string; full_name: string; role: "candidate" | "admin"; is_active: boolean; created_at: string;
  attempts: number; interviews: number; coding_submissions: number; last_active_at: string | null;
};
type Page = { items: AdminUser[]; total: number; page: number; page_size: number };

/** All accounts with their activity; promote / demote admins and disable / enable accounts. */
export function UsersPanel() {
  const { user: me } = useAuth();
  const [q, setQ] = useState("");
  const [role, setRole] = useState("");
  const [page, setPage] = useState(1);
  const list = useApi(() => api<Page>("/admin/users", { query: { q, role, page, page_size: 25 } }), [q, role, page]);
  const [msg, setMsg] = useState<{ tone: "success" | "danger"; text: string } | null>(null);
  const [resetLink, setResetLink] = useState<{ email: string; link: string; expires_at: string } | null>(null);
  const [copied, setCopied] = useState(false);

  async function makeResetLink(u: AdminUser) {
    if (!window.confirm(`Create a one-time password reset link for ${u.email}? Any earlier link stops working.`)) return;
    try {
      const r = await api<{ link: string; expires_at: string }>(`/admin/users/${u.id}/reset-link`, { method: "POST" });
      setResetLink({ email: u.email, ...r });
      setCopied(false);
      setMsg(null);
    } catch (e) {
      setMsg({ tone: "danger", text: errorMessage(e) });
    }
  }

  async function update(u: AdminUser, change: { role?: "candidate" | "admin"; is_active?: boolean }, question: string) {
    if (!window.confirm(question)) return;
    try {
      await api(`/admin/users/${u.id}`, { method: "PATCH", body: change });
      setMsg({ tone: "success", text: `Updated ${u.email}.` });
      list.reload();
    } catch (e) {
      setMsg({ tone: "danger", text: errorMessage(e) });
    }
  }

  const pages = list.data ? Math.max(1, Math.ceil(list.data.total / list.data.page_size)) : 1;
  return (
    <Card>
      <CardTitle>Users</CardTitle>
      <p className="mt-1 text-sm text-muted">A disabled account cannot log in, and its current session stops working. You cannot change your own account here.</p>
      <div className="mt-3 grid gap-2 sm:grid-cols-3">
        <Input aria-label="Search users" placeholder="Search email or name" value={q} onChange={(e) => { setQ(e.target.value); setPage(1); }} />
        <Select aria-label="Role" value={role} onChange={(e) => { setRole(e.target.value); setPage(1); }}>
          <option value="">All roles</option>
          <option value="candidate">Candidates</option>
          <option value="admin">Admins</option>
        </Select>
      </div>
      {msg && <Alert tone={msg.tone} className="mt-3">{msg.text}</Alert>}
      {resetLink && (
        <Alert tone="info" className="mt-3" title={`Reset link for ${resetLink.email}`}>
          <p>Send this link to the user privately. It works once and expires {new Date(resetLink.expires_at).toLocaleString()}.</p>
          <div className="mt-2 flex flex-col gap-2 sm:flex-row">
            <Input readOnly aria-label="Reset link" value={resetLink.link} onFocus={(e) => e.currentTarget.select()} className="font-mono text-xs" />
            <Button
              size="sm"
              variant="secondary"
              onClick={async () => {
                await navigator.clipboard?.writeText(resetLink.link).catch(() => undefined);
                setCopied(true);
              }}
            >
              {copied ? "Copied" : "Copy link"}
            </Button>
            <Button size="sm" variant="ghost" onClick={() => setResetLink(null)}>Done</Button>
          </div>
        </Alert>
      )}
      <LoadState loading={list.loading && !list.data} error={list.error} onRetry={list.reload} />
      {list.data && (
        <>
          <div className="mt-3 overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="text-xs uppercase text-muted">
                <tr>
                  <th className="py-2 pr-3">User</th><th className="pr-3">Role</th><th className="pr-3">Status</th>
                  <th className="pr-3">Tests / interviews / code</th><th className="pr-3">Last active</th><th className="pr-3">Joined</th><th>Actions</th>
                </tr>
              </thead>
              <tbody>
                {list.data.items.map((u) => {
                  const self = u.id === me?.id;
                  return (
                    <tr key={u.id} className="border-t border-border align-top">
                      <td className="py-2 pr-3"><p className="font-medium">{u.full_name}</p><p className="text-xs text-muted">{u.email}</p></td>
                      <td className="pr-3"><Badge tone={u.role === "admin" ? "primary" : "neutral"}>{u.role}</Badge></td>
                      <td className="pr-3"><Badge tone={u.is_active ? "success" : "danger"}>{u.is_active ? "active" : "disabled"}</Badge></td>
                      <td className="pr-3">{u.attempts} / {u.interviews} / {u.coding_submissions}</td>
                      <td className="pr-3">{formatDate(u.last_active_at)}</td>
                      <td className="pr-3">{formatDate(u.created_at)}</td>
                      <td className="py-2">
                        {self ? (
                          <span className="text-xs text-muted">You</span>
                        ) : (
                          <div className="flex flex-wrap gap-2">
                            {u.role === "admin" ? (
                              <Button size="sm" variant="secondary" onClick={() => update(u, { role: "candidate" }, `Remove admin access from ${u.email}?`)}>Make candidate</Button>
                            ) : (
                              <Button size="sm" variant="secondary" onClick={() => update(u, { role: "admin" }, `Give ${u.email} full admin access?`)}>Make admin</Button>
                            )}
                            {u.is_active && (
                              <Button size="sm" variant="secondary" onClick={() => makeResetLink(u)}>Reset link</Button>
                            )}
                            {u.is_active ? (
                              <Button size="sm" variant="danger" onClick={() => update(u, { is_active: false }, `Disable ${u.email}? They will be logged out and cannot log in.`)}>Disable</Button>
                            ) : (
                              <Button size="sm" variant="secondary" onClick={() => update(u, { is_active: true }, `Enable ${u.email} again?`)}>Enable</Button>
                            )}
                          </div>
                        )}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
          <div className="mt-4 flex items-center gap-2 text-sm">
            <Button size="sm" variant="secondary" disabled={page <= 1} onClick={() => setPage((p) => p - 1)}>Previous</Button>
            <span>Page {page} of {pages} · {list.data.total} users</span>
            <Button size="sm" variant="secondary" disabled={page >= pages} onClick={() => setPage((p) => p + 1)}>Next</Button>
          </div>
        </>
      )}
    </Card>
  );
}
