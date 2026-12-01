"use client";

import { Flag } from "lucide-react";
import { useState } from "react";
import { Alert, Button, Field, Input, Textarea } from "@/components/ui";
import { api, errorMessage } from "@/lib/api";

/** "Report a wrong answer": reason + optional correct answer. 3+ different users hide the question until review. */
export function ReportWrongAnswer({ endpoint, extra }: { endpoint: string; extra?: Record<string, unknown> }) {
  const [open, setOpen] = useState(false);
  const [reason, setReason] = useState("");
  const [suggested, setSuggested] = useState("");
  const [busy, setBusy] = useState(false);
  const [done, setDone] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      await api(endpoint, { method: "POST", body: { ...extra, reason, suggested_answer: suggested || null } });
      setDone("Thanks! An admin will review this question. You'll get a notification when it's resolved.");
      setOpen(false);
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  if (done) return <p className="text-xs text-success">{done}</p>;
  if (!open)
    return (
      <button type="button" onClick={() => setOpen(true)} className="inline-flex items-center gap-1 text-xs text-muted underline hover:text-danger">
        <Flag className="h-3 w-3" aria-hidden /> Report a wrong answer
      </button>
    );
  return (
    <form onSubmit={submit} className="mt-2 space-y-2 rounded-md border border-border p-3">
      <Field label="What is wrong?" htmlFor={`${endpoint}-reason`}>
        <Textarea id={`${endpoint}-reason`} required minLength={5} maxLength={1000} rows={2} value={reason}
          onChange={(e) => setReason(e.target.value)} placeholder="e.g. The marked answer should be 42 because..." />
      </Field>
      <Field label="Correct answer (optional)" htmlFor={`${endpoint}-suggested`}>
        <Input id={`${endpoint}-suggested`} maxLength={500} value={suggested} onChange={(e) => setSuggested(e.target.value)} />
      </Field>
      {error && <Alert tone="danger">{error}</Alert>}
      <div className="flex gap-2">
        <Button size="sm" type="submit" loading={busy} disabled={reason.trim().length < 5}>Send report</Button>
        <Button size="sm" type="button" variant="ghost" onClick={() => setOpen(false)}>Cancel</Button>
      </div>
    </form>
  );
}
