"use client";

import { useState } from "react";
import { Alert, Badge, Button, Card, CardTitle, LoadState } from "@/components/ui";
import { api, errorMessage } from "@/lib/api";
import { useApi } from "@/lib/use-api";
import { formatDate } from "@/lib/utils";

type Batch = {
  id: number; batch_number: number; status: string; size_target: number; size: number | null; ai_count: number | null;
  authentic_count: number | null; served_count: number | null; utilization: number | null; created_at: string;
  activated_at: string | null; completed_at: string | null;
};
type Report = {
  total_active: number; ai_generated: number; authentic: number; ai_ratio: number | null; target_ai_ratio: number;
  reserve: number; blank_company_active: number;
  by_company: { slug: string; name: string; total: number; ai: number; authentic: number; topics: number; ai_ratio: number | null }[];
};
type Batches = {
  next_batch_due: boolean;
  current: { utilization?: number; threshold?: number };
  batches: Batch[];
  audit: { id: number; batch_id: number | null; action: string; status: string; message: string; created_at: string }[];
};

const STATUS_TONE: Record<string, "success" | "warning" | "danger" | "neutral" | "primary"> = {
  active: "success", ok: "success", created: "success", building: "primary", completed: "neutral",
  skipped: "warning", failed: "danger", error: "danger",
};
const pct = (v: number | null | undefined) => (v == null ? "-" : `${Math.round(v * 100)}%`);

/** Batches, 70/30 mix per company, and the pool audit log, with rebalance / next-batch actions. */
export function PoolPanel() {
  const report = useApi(() => api<Report>("/admin/question-pool/report"));
  const batches = useApi(() => api<Batches>("/admin/question-pool/batches"));
  const [msg, setMsg] = useState<{ tone: "success" | "danger" | "info"; text: string } | null>(null);
  const [busy, setBusy] = useState<string | null>(null);

  async function run(kind: "rebalance" | "next" | "force") {
    if (kind === "force" && !window.confirm("Build the next batch now, even below the threshold? This can generate many questions and take a long time.")) return;
    setBusy(kind);
    try {
      if (kind === "rebalance") {
        const r = await api<{ moved_to_reserve: number }>("/admin/question-pool/rebalance", { method: "POST" });
        setMsg({ tone: "success", text: `Rebalanced: ${r.moved_to_reserve} AI questions moved to the reserve.` });
      } else {
        const r = await api<{ status: string; message?: string }>("/admin/question-pool/next-batch", {
          method: "POST", query: { force: kind === "force" },
        });
        setMsg(r.status === "started"
          ? { tone: "info", text: "Next batch started in the background. Refresh in a few minutes to see progress in the audit log." }
          : { tone: "info", text: r.message ?? r.status });
      }
      report.reload();
      batches.reload();
    } catch (e) {
      setMsg({ tone: "danger", text: errorMessage(e) });
    } finally {
      setBusy(null);
    }
  }

  const r = report.data;
  return (
    <div className="space-y-4">
      {msg && <Alert tone={msg.tone}>{msg.text}</Alert>}
      <Card>
        <div className="flex flex-col gap-3 sm:flex-row sm:items-start sm:justify-between">
          <div>
            <CardTitle>Live pool</CardTitle>
            {r && (
              <p className="mt-1 text-sm text-muted">
                {r.total_active} live questions · {r.ai_generated} AI ({pct(r.ai_ratio)}) · {r.authentic} authentic ·
                target {pct(r.target_ai_ratio)} AI · {r.reserve} in reserve
                {r.blank_company_active > 0 && ` · ${r.blank_company_active} without a company`}
              </p>
            )}
            {batches.data && (
              <p className="mt-1 text-sm text-muted">
                Utilization {pct(batches.data.current.utilization)} of {pct(batches.data.current.threshold)} threshold ·{" "}
                {batches.data.next_batch_due ? "next batch is due" : "next batch not due yet"}
              </p>
            )}
          </div>
          <div className="flex flex-wrap gap-2">
            <Button size="sm" variant="secondary" loading={busy === "rebalance"} onClick={() => run("rebalance")}>Rebalance 70/30</Button>
            <Button size="sm" variant="secondary" loading={busy === "next"} onClick={() => run("next")}>Next batch (if due)</Button>
            <Button size="sm" loading={busy === "force"} onClick={() => run("force")}>Force next batch</Button>
          </div>
        </div>
        <LoadState loading={report.loading && !r} error={report.error} onRetry={report.reload} />
        {r && (
          <div className="mt-4 overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="text-xs uppercase text-muted">
                <tr><th className="py-2 pr-3">Company</th><th className="pr-3">Live</th><th className="pr-3">AI</th><th className="pr-3">Authentic</th><th className="pr-3">AI share</th><th>Topics</th></tr>
              </thead>
              <tbody>
                {r.by_company.map((c) => (
                  <tr key={c.slug} className="border-t border-border">
                    <td className="py-2 pr-3 font-medium">{c.name}</td>
                    <td className="pr-3">{c.total}</td>
                    <td className="pr-3">{c.ai}</td>
                    <td className="pr-3">{c.authentic}</td>
                    <td className="pr-3">
                      <Badge tone={c.ai_ratio == null ? "neutral" : Math.abs(c.ai_ratio - r.target_ai_ratio) <= 0.08 ? "success" : "warning"}>{pct(c.ai_ratio)}</Badge>
                    </td>
                    <td>{c.topics}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>

      <Card>
        <CardTitle>Batches</CardTitle>
        <LoadState loading={batches.loading && !batches.data} error={batches.error} onRetry={batches.reload} />
        {batches.data && (
          <div className="mt-3 overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="text-xs uppercase text-muted">
                <tr><th className="py-2 pr-3">#</th><th className="pr-3">Status</th><th className="pr-3">Size</th><th className="pr-3">AI / authentic</th><th className="pr-3">Used</th><th className="pr-3">Activated</th><th>Completed</th></tr>
              </thead>
              <tbody>
                {batches.data.batches.map((b) => (
                  <tr key={b.id} className="border-t border-border">
                    <td className="py-2 pr-3 font-medium">{b.batch_number}</td>
                    <td className="pr-3"><Badge tone={STATUS_TONE[b.status] ?? "neutral"}>{b.status}</Badge></td>
                    <td className="pr-3">{b.size ?? "-"} / {b.size_target}</td>
                    <td className="pr-3">{b.ai_count ?? "-"} / {b.authentic_count ?? "-"}</td>
                    <td className="pr-3">{b.served_count ?? "-"} ({pct(b.utilization)})</td>
                    <td className="pr-3">{formatDate(b.activated_at)}</td>
                    <td>{formatDate(b.completed_at)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>

      <Card>
        <div className="flex items-center justify-between gap-2">
          <CardTitle>Audit log</CardTitle>
          <Button size="sm" variant="ghost" onClick={batches.reload}>Refresh</Button>
        </div>
        {batches.data?.audit.length === 0 && <p className="mt-2 text-sm text-muted">Nothing logged yet.</p>}
        <ul className="mt-3 space-y-2 text-sm">
          {batches.data?.audit.map((a) => (
            <li key={a.id} className="flex flex-wrap items-start gap-2 border-t border-border pt-2">
              <Badge tone={STATUS_TONE[a.status] ?? "neutral"}>{a.status}</Badge>
              <span className="font-medium">{a.action}</span>
              <span className="text-muted">{formatDate(a.created_at)}{a.batch_id ? ` · batch id ${a.batch_id}` : ""}</span>
              <p className="w-full text-muted">{a.message}</p>
            </li>
          ))}
        </ul>
      </Card>
    </div>
  );
}
