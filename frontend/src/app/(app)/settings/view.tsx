"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";
import { Alert, Badge, Button, Card, CardTitle, Field, Input, PageHeader } from "@/components/ui";
import { api, errorMessage } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { useApi } from "@/lib/use-api";

type Integrations = Record<string, Record<string, unknown>>;

export default function SettingsPage() {
  const { user, refresh, logout } = useAuth();
  const router = useRouter();
  const ready = useApi(() => api<{ integrations: Integrations }>("/health/ready"));
  const [name, setName] = useState(user?.full_name ?? "");
  const [msg, setMsg] = useState<{ tone: "success" | "danger"; text: string } | null>(null);
  const [confirmText, setConfirmText] = useState("");

  async function saveName(e: React.FormEvent) {
    e.preventDefault();
    try {
      await api("/auth/me", { method: "PATCH", body: { full_name: name } });
      await refresh();
      setMsg({ tone: "success", text: "Name updated." });
    } catch (err) {
      setMsg({ tone: "danger", text: errorMessage(err) });
    }
  }

  async function changePassword(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const f = new FormData(e.currentTarget);
    try {
      await api("/auth/me/password", { method: "POST", body: { current_password: f.get("current"), new_password: f.get("new") } });
      setMsg({ tone: "success", text: "Password changed." });
      e.currentTarget.reset();
    } catch (err) {
      setMsg({ tone: "danger", text: errorMessage(err) });
    }
  }

  async function deleteAccount() {
    try {
      await api("/auth/me", { method: "DELETE" });
      await logout();
      router.push("/");
    } catch (err) {
      setMsg({ tone: "danger", text: errorMessage(err) });
    }
  }

  return (
    <>
      <PageHeader title="Settings" />
      {msg && <Alert tone={msg.tone} className="mb-4">{msg.text}</Alert>}
      <div className="grid gap-4 lg:grid-cols-2">
        <Card>
          <CardTitle>Profile</CardTitle>
          <form onSubmit={saveName} className="mt-3 space-y-3">
            <Field label="Full name" htmlFor="name"><Input id="name" value={name} maxLength={120} onChange={(e) => setName(e.target.value)} /></Field>
            <p className="text-sm text-muted">Email: {user?.email} · Role: {user?.role}</p>
            <Button type="submit" size="sm">Save</Button>
          </form>
        </Card>
        <Card>
          <CardTitle>Change password</CardTitle>
          <form onSubmit={changePassword} className="mt-3 space-y-3">
            <Field label="Current password" htmlFor="current"><Input id="current" name="current" type="password" required autoComplete="current-password" /></Field>
            <Field label="New password" htmlFor="new" hint="At least 8 characters with letters and numbers.">
              <Input id="new" name="new" type="password" required minLength={8} maxLength={72} autoComplete="new-password" />
            </Field>
            <Button type="submit" size="sm">Change password</Button>
          </form>
        </Card>
        <Card>
          <CardTitle>Platform integrations</CardTitle>
          <p className="mt-1 text-xs text-muted">What this server has configured. Mock means a built-in rule-based stand-in.</p>
          <ul className="mt-3 space-y-1.5 text-sm">
            {ready.data &&
              Object.entries(ready.data.integrations).map(([k, v]) => {
                const mock = v.is_mock === true;
                const available = v.available !== false && v.configured !== false;
                return (
                  <li key={k} className="flex items-center justify-between gap-2">
                    <span className="capitalize">{k.replace(/_/g, " ")}</span>
                    <span className="flex items-center gap-1.5">
                      <span className="text-xs text-muted">{String(v.provider ?? v.mode ?? "")}</span>
                      <Badge tone={!available ? "danger" : mock ? "warning" : "success"}>{!available ? "Unavailable" : mock ? "Mock" : "Active"}</Badge>
                    </span>
                  </li>
                );
              })}
          </ul>
        </Card>
        <Card>
          <CardTitle>Your data</CardTitle>
          <p className="mt-1 text-sm text-muted">
            Resumes and interviews can be deleted individually from their pages. Deleting your account removes all your
            attempts, interviews, transcripts, resumes, camera summaries and code submissions permanently.
          </p>
          <Field label='Type "DELETE" to confirm' htmlFor="confirm">
            <Input id="confirm" value={confirmText} onChange={(e) => setConfirmText(e.target.value)} />
          </Field>
          <Button variant="danger" size="sm" className="mt-3" disabled={confirmText !== "DELETE"} onClick={deleteAccount}>
            Delete my account and data
          </Button>
        </Card>
      </div>
    </>
  );
}
