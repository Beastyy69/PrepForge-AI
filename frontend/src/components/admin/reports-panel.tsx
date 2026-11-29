"use client";

import { useState } from "react";
import { Alert, Badge, Button, Card, CardTitle, Input, LoadState, Select } from "@/components/ui";
import { api, errorMessage } from "@/lib/api";
import { useApi } from "@/lib/use-api";

type Group = {
  group: string;
  question_id: number | null;
  attempt_item_id: number | null;
  report_count: number;
  is_hidden: boolean;
  kinds: string[];
  question_text: string;
  options: string[] | null;
  correct_option_index: number | null;
  numeric_answer: number | null;
  topic: string | null;
  answer_check: string | null;
  is_variant: boolean;
  reports: { id: number; reason: string; suggested_answer: string | null; kind: string; shown_options: string[] | null }[];
};

/** "Reported questions" queue, most reported first. Fix -> new key, admin-verified, past attempts rescored, reporters notified. */
export function ReportsPanel() {
  const queue = useApi(() => api<Group[]>("/admin/reports"));
  const [msg, setMsg] = useState<{ tone: "success" | "danger"; text: string } | null>(null);

  return (
    <Card className="lg:col-span-3">
      <CardTitle>Reported questions</CardTitle>
      <p className="mt-1 text-sm text-muted">
        Questions stay live after one report. Three or more different users hide a question automatically until you review it.
      </p>
      {msg && <Alert tone={msg.tone} className="mt-3">{msg.text}</Alert>}
      <LoadState loading={queue.loading} error={queue.error} onRetry={queue.reload} />
      {queue.data?.length === 0 && <p className="mt-3 text-sm text-muted">No open reports.</p>}
      <ul className="mt-3 space-y-3">
        {queue.data?.map((g) => (
          <ReportGroup key={g.group} g={g} onDone={(text, ok) => { setMsg({ tone: ok ? "success" : "danger", text }); if (ok) queue.reload(); }} />
        ))}
      </ul>
    </Card>
  );
}

function ReportGroup({ g, onDone }: { g: Group; onDone: (text: string, ok: boolean) => void }) {
  const [key, setKey] = useState<string>(g.correct_option_index != null ? String(g.correct_option_index) : "");
  const [numeric, setNumeric] = useState(g.numeric_answer != null ? String(g.numeric_answer) : "");
  const [note, setNote] = useState("");
  const [busy, setBusy] = useState(false);

  async function resolve(action: "fix" | "dismiss" | "reject") {
    setBusy(true);
    try {
      const body: Record<string, unknown> = { action, note: note || null };
      if (action === "fix") {
        if (g.options) body.correct_option_index = Number(key);
        else body.numeric_answer = Number(numeric);
      }
      const url = g.question_id
        ? `/admin/reports/questions/${g.question_id}/resolve`
        : `/admin/reports/${g.reports[0].id}/resolve`;
      const r = await api<{ reports_closed: number; attempts_rescored: number; notified: number }>(url, { method: "POST", body });
      onDone(`Closed ${r.reports_closed} report(s), rescored ${r.attempts_rescored} attempt(s), notified ${r.notified} user(s).`, true);
    } catch (e) {
      onDone(errorMessage(e), false);
    } finally {
      setBusy(false);
    }
  }

  return (
    <li className="rounded-md border border-border p-3">
      <div className="mb-1 flex flex-wrap items-center gap-2 text-xs">
        <Badge tone="danger">{g.report_count} report{g.report_count === 1 ? "" : "s"}</Badge>
        {g.is_hidden && <Badge tone="warning">Hidden from students</Badge>}
        {g.kinds.includes("source_conflict") && <Badge tone="warning">Published sources disagree</Badge>}
        {g.is_variant && <Badge>Template variant (fix applies to this attempt only)</Badge>}
        {g.topic && <Badge>{g.topic}</Badge>}
        {g.question_id && <span className="text-muted">Question #{g.question_id}</span>}
        {g.answer_check && <span className="text-muted">· checked: {g.answer_check}</span>}
      </div>
      <p className="whitespace-pre-wrap text-sm font-medium">{g.question_text}</p>
      {g.options && (
        <ol className="mt-1 list-[upper-alpha] pl-6 text-sm">
          {g.options.map((o, i) => (
            <li key={i} className={i === g.correct_option_index ? "font-semibold text-success" : ""}>
              {o} {i === g.correct_option_index && "(current key)"}
            </li>
          ))}
        </ol>
      )}
      <ul className="mt-2 space-y-1 text-xs">
        {g.reports.map((r) => (
          <li key={r.id} className="rounded bg-surface-muted p-2">
            {r.reason}
            {r.suggested_answer && <span className="block text-muted">Suggested: {r.suggested_answer}</span>}
          </li>
        ))}
      </ul>
      <div className="mt-2 flex flex-wrap items-end gap-2">
        {g.options ? (
          <Select aria-label="Correct option" className="w-56" value={key} onChange={(e) => setKey(e.target.value)}>
            {g.options.map((o, i) => (
              <option key={i} value={i}>{String.fromCharCode(65 + i)}. {o.slice(0, 40)}</option>
            ))}
          </Select>
        ) : (
          <Input aria-label="Correct numeric answer" className="w-40" value={numeric} onChange={(e) => setNumeric(e.target.value)} />
        )}
        <Input aria-label="Note to reporters" className="w-64" placeholder="Note (optional)" value={note} onChange={(e) => setNote(e.target.value)} />
        <Button size="sm" loading={busy} onClick={() => resolve("fix")}>Save corrected key</Button>
        <Button size="sm" variant="secondary" disabled={busy} onClick={() => resolve("dismiss")}>Answer is correct</Button>
        {g.question_id && (
          <Button size="sm" variant="danger" disabled={busy} onClick={() => resolve("reject")}>Remove question</Button>
        )}
      </div>
    </li>
  );
}
