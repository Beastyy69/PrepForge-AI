"use client";

import { useState } from "react";
import { Alert, Badge, Button, Card, CardTitle, Input, LoadState, Select } from "@/components/ui";
import { Provenance } from "@/components/questions/provenance";
import { api, errorMessage } from "@/lib/api";
import { useApi } from "@/lib/use-api";
import { SOURCE_LABELS } from "@/lib/utils";

type Question = {
  id: number; question_text: string; topic: string; difficulty: string; question_type: string; options: string[] | null;
  source_type: string; source_url: string | null; source_name: string | null; verification_status: string;
  is_active: boolean; batch_id: number | null; tags: string[]; similar_to: string | null; check_summary: string | null;
  answer_check_label: string | null; company: { slug: string; name: string } | null;
};
type Page = { items: Question[]; total: number; page: number; page_size: number };

const REVIEW_TONE: Record<string, "success" | "warning" | "danger" | "neutral"> = {
  verified: "success", reviewed: "success", unverified: "warning", rejected: "danger",
};

/** Browse every question (admins also see hidden / reserve ones), approve, reject or delete. */
export function QuestionsPanel() {
  const companies = useApi(() => api<{ slug: string; name: string }[]>("/companies"));
  const [filters, setFilters] = useState({ q: "", company: "", source_type: "", verification_status: "" });
  const [page, setPage] = useState(1);
  const list = useApi(() => api<Page>("/questions", { query: { ...filters, page, page_size: 20 } }), [filters, page]);
  const [msg, setMsg] = useState<{ tone: "success" | "danger"; text: string } | null>(null);

  function setFilter(key: keyof typeof filters, value: string) {
    setFilters((f) => ({ ...f, [key]: value }));
    setPage(1);
  }

  async function review(id: number, status: "verified" | "rejected" | "unverified") {
    try {
      await api(`/questions/${id}/review`, { method: "PATCH", body: { verification_status: status } });
      setMsg({ tone: "success", text: `Question #${id} marked ${status}.` });
      list.reload();
    } catch (e) {
      setMsg({ tone: "danger", text: errorMessage(e) });
    }
  }

  async function remove(id: number) {
    if (!window.confirm(`Delete question #${id} permanently? Past attempts keep their copy, but this cannot be undone.`)) return;
    try {
      await api(`/questions/${id}`, { method: "DELETE" });
      setMsg({ tone: "success", text: `Question #${id} deleted.` });
      list.reload();
    } catch (e) {
      setMsg({ tone: "danger", text: errorMessage(e) });
    }
  }

  const pages = list.data ? Math.max(1, Math.ceil(list.data.total / list.data.page_size)) : 1;
  return (
    <Card>
      <CardTitle>Questions</CardTitle>
      <p className="mt-1 text-sm text-muted">Rejected questions are never shown to candidates. Approving marks a question as verified by an admin.</p>
      <div className="mt-3 grid gap-2 sm:grid-cols-4">
        <Input aria-label="Search questions" placeholder="Search text" value={filters.q} onChange={(e) => setFilter("q", e.target.value)} />
        <Select aria-label="Company" value={filters.company} onChange={(e) => setFilter("company", e.target.value)}>
          <option value="">All companies</option>
          {companies.data?.map((c) => <option key={c.slug} value={c.slug}>{c.name}</option>)}
        </Select>
        <Select aria-label="Source" value={filters.source_type} onChange={(e) => setFilter("source_type", e.target.value)}>
          <option value="">All sources</option>
          {["ai_generated", "authentic"].map((k) => <option key={k} value={k}>{SOURCE_LABELS[k]}</option>)}
        </Select>
        <Select aria-label="Review status" value={filters.verification_status} onChange={(e) => setFilter("verification_status", e.target.value)}>
          <option value="">Any review status</option>
          {["unverified", "reviewed", "verified", "rejected"].map((k) => <option key={k} value={k}>{k}</option>)}
        </Select>
      </div>
      {msg && <Alert tone={msg.tone} className="mt-3">{msg.text}</Alert>}
      <LoadState loading={list.loading && !list.data} error={list.error} onRetry={list.reload} />
      {list.data && (
        <>
          <p className="mt-3 text-sm text-muted">{list.data.total} questions</p>
          <ul className="mt-2 space-y-3">
            {list.data.items.map((q) => (
              <li key={q.id} className="rounded-md border border-border p-3">
                <div className="flex flex-wrap items-center gap-2 text-xs">
                  <span className="font-medium">#{q.id}</span>
                  {q.company && <Badge>{q.company.name}</Badge>}
                  <Badge>{q.topic}</Badge>
                  <Badge>{q.difficulty}</Badge>
                  <Badge tone={REVIEW_TONE[q.verification_status] ?? "neutral"}>{q.verification_status}</Badge>
                  {!q.is_active && <Badge tone="warning">{q.batch_id ? "not live" : "reserve"}</Badge>}
                </div>
                <p className="mt-2 whitespace-pre-wrap text-sm">{q.question_text}</p>
                {q.options && (
                  <ol className="mt-1 list-[upper-alpha] pl-6 text-sm text-muted">{q.options.map((o, i) => <li key={i}>{o}</li>)}</ol>
                )}
                <div className="mt-2"><Provenance source={q} /></div>
                <div className="mt-3 flex flex-wrap gap-2">
                  <Button size="sm" variant="secondary" onClick={() => review(q.id, "verified")} disabled={q.verification_status === "verified"}>Approve</Button>
                  <Button size="sm" variant="secondary" onClick={() => review(q.id, "rejected")} disabled={q.verification_status === "rejected"}>Reject</Button>
                  {q.verification_status === "rejected" && (
                    <Button size="sm" variant="ghost" onClick={() => review(q.id, "unverified")}>Restore</Button>
                  )}
                  <Button size="sm" variant="danger" onClick={() => remove(q.id)}>Delete</Button>
                </div>
              </li>
            ))}
          </ul>
          <div className="mt-4 flex items-center gap-2 text-sm">
            <Button size="sm" variant="secondary" disabled={page <= 1} onClick={() => setPage((p) => p - 1)}>Previous</Button>
            <span>Page {page} of {pages}</span>
            <Button size="sm" variant="secondary" disabled={page >= pages} onClick={() => setPage((p) => p + 1)}>Next</Button>
          </div>
        </>
      )}
    </Card>
  );
}
