"use client";

import { useState } from "react";
import { RefreshCw } from "lucide-react";
import { Alert, Button, Card, CardTitle, LoadState } from "@/components/ui";
import { api, errorMessage } from "@/lib/api";
import { useApi } from "@/lib/use-api";

type Row = {
  category: string;
  batch_number: number | null;
  size: number;
  ai: number;
  authentic: number;
  used: number;
  utilization: number;
  threshold: number;
  batches_completed: number;
  reserve_authentic: number;
  reserve_ai: number;
  retired: number;
  total: number;
};

const LABEL: Record<string, string> = {
  technical: "Technical",
  hr: "HR",
  behavioural: "Behavioural",
  managerial: "Managerial",
  ui_ux_design: "UI/UX design",
};

/** Interview question bank (separate from the MCQ pool): one 60% AI / 40% authentic batch per category. */
export function InterviewBankPanel() {
  const data = useApi(() => api<Row[]>("/admin/interview-bank"));
  const [busy, setBusy] = useState<string | null>(null);
  const [msg, setMsg] = useState<{ tone: "success" | "danger"; text: string } | null>(null);

  async function rebuild(category: string) {
    if (!window.confirm(`Start a new ${LABEL[category] ?? category} batch now? Used questions are retired and new AI questions are generated.`)) return;
    setBusy(category);
    setMsg(null);
    try {
      const r = await api<{ batch_number: number; ai: number; authentic: number }>(`/admin/interview-bank/${category}/rebuild`, { method: "POST" });
      setMsg({ tone: "success", text: `${LABEL[category]}: batch ${r.batch_number} is active (${r.ai} AI + ${r.authentic} authentic).` });
      data.reload();
    } catch (e) {
      setMsg({ tone: "danger", text: errorMessage(e) });
    } finally {
      setBusy(null);
    }
  }

  return (
    <Card>
      <CardTitle>Interview question bank</CardTitle>
      <p className="mt-1 text-sm text-muted">
        Separate from the MCQ question pool. Every interview type has its own active batch: 60% AI-generated, 40% authentic (with a source).
        When 90% of a batch has been asked in interviews, a new batch is built automatically: unused questions carry over, used ones retire,
        and fresh AI questions are generated.
      </p>
      {msg && <Alert tone={msg.tone} className="mt-3">{msg.text}</Alert>}
      <LoadState loading={data.loading} error={data.error} onRetry={data.reload} />
      {data.data && (
        <div className="mt-4 overflow-x-auto">
          <table className="w-full text-sm">
            <thead className="border-b border-border text-left text-xs text-muted">
              <tr>
                <th scope="col" className="py-2 pr-3 font-medium">Type</th>
                <th scope="col" className="py-2 pr-3 font-medium">Batch</th>
                <th scope="col" className="py-2 pr-3 font-medium">AI : authentic</th>
                <th scope="col" className="py-2 pr-3 font-medium">Used (new batch at {Math.round((data.data[0]?.threshold ?? 0.9) * 100)}%)</th>
                <th scope="col" className="py-2 pr-3 font-medium">Reserve (auth / AI)</th>
                <th scope="col" className="py-2 pr-3 font-medium">Retired</th>
                <th scope="col" className="py-2 font-medium"><span className="sr-only">Actions</span></th>
              </tr>
            </thead>
            <tbody className="divide-y divide-border">
              {data.data.map((r) => (
                <tr key={r.category}>
                  <td className="py-2 pr-3 font-medium">{LABEL[r.category] ?? r.category}</td>
                  <td className="py-2 pr-3">#{r.batch_number ?? "-"} <span className="text-xs text-muted">({r.batches_completed} done)</span></td>
                  <td className="py-2 pr-3">{r.ai} : {r.authentic}</td>
                  <td className="py-2 pr-3">
                    <div className="flex items-center gap-2">
                      <div className="h-1.5 w-24 overflow-hidden rounded-full bg-surface-muted">
                        <div className="h-full rounded-full bg-primary" style={{ width: `${Math.min(100, r.utilization * 100)}%` }} />
                      </div>
                      <span className="text-xs text-muted">{r.used}/{r.size}</span>
                    </div>
                  </td>
                  <td className="py-2 pr-3 text-muted">{r.reserve_authentic} / {r.reserve_ai}</td>
                  <td className="py-2 pr-3 text-muted">{r.retired}</td>
                  <td className="py-2 text-right">
                    <Button variant="secondary" size="sm" loading={busy === r.category} onClick={() => rebuild(r.category)}>
                      <RefreshCw aria-hidden className="size-4" /> New batch
                    </Button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </Card>
  );
}
