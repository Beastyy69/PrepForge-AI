"use client";

import { useState } from "react";
import { CircleCheck, CircleX } from "lucide-react";
import { Alert, Badge, Button, Card, CardTitle, Input, LoadState, Select } from "@/components/ui";
import { Provenance } from "@/components/questions/provenance";
import { api, errorMessage } from "@/lib/api";
import { useApi } from "@/lib/use-api";
import { cn, SOURCE_LABELS } from "@/lib/utils";

type Question = {
  id: number; question_text: string; topic: string; difficulty: string; question_type: string; options: string[] | null;
  source_type: string; source_url: string | null; source_name: string | null; verification_status: string;
  is_active: boolean; batch_id: number | null; tags: string[]; similar_to: string | null; check_summary: string | null;
  answer_check_label: string | null; company: { slug: string; name: string } | null;
  // admin list includes the answer key and how it was checked
  correct_option_index: number | null; numeric_answer: number | null; numeric_tolerance: number | null;
  explanation: string | null; answer_check: string | null;
  generation_meta: { generator?: string; checks?: Record<string, string> } | null;
};
type Page = { items: Question[]; total: number; page: number; page_size: number };

const REVIEW_TONE: Record<string, "success" | "warning" | "danger" | "neutral"> = {
  verified: "success", reviewed: "success", unverified: "warning", rejected: "danger",
};

const CHECK_LABEL: Record<string, string> = {
  admin_verified: "Approved by an admin",
  code_computed: "Answer calculated by code (template)",
  code_executed: "Answer from running the code in the sandbox",
  published_source: "Answer matches a published source",
  ai_checked: "Independent AI solves agreed",
};

/** Problems an admin should look at before approving (computed in the browser, no AI). */
function warnings(q: Question): string[] {
  const out: string[] = [];
  if (q.question_type === "mcq") {
    const opts = (q.options ?? []).map((o) => o.trim().toLowerCase());
    if (opts.length < 2) out.push("Fewer than 2 options");
    if (new Set(opts).size !== opts.length) out.push("Two options are identical");
    if (q.correct_option_index == null) out.push("No answer key");
    else if (q.correct_option_index < 0 || q.correct_option_index >= opts.length) out.push("Answer key points to a missing option");
  }
  if (q.question_type === "numeric" && q.numeric_answer == null) out.push("No numeric answer");
  if (!q.explanation?.trim()) out.push("No explanation / model answer");
  const failed = Object.entries(q.generation_meta?.checks ?? {}).filter(([, v]) => typeof v === "string" && !v.startsWith("pass"));
  if (failed.length) out.push(`${failed.length} automatic check(s) did not pass`);
  return out;
}

function ReviewCard({ q, onReview, onDelete }: { q: Question; onReview: (s: "verified" | "rejected" | "unverified") => void; onDelete: () => void }) {
  const warn = warnings(q);
  const checks = Object.entries(q.generation_meta?.checks ?? {});
  return (
    <li className="rounded-lg border border-border p-4">
      <div className="flex flex-wrap items-center gap-2 text-xs">
        <span className="font-medium">#{q.id}</span>
        {q.company && <Badge>{q.company.name}</Badge>}
        <Badge>{q.topic}</Badge>
        <Badge>{q.difficulty}</Badge>
        <Badge>{q.question_type === "mcq" ? "MCQ" : q.question_type}</Badge>
        <Badge tone={REVIEW_TONE[q.verification_status] ?? "neutral"}>{q.verification_status}</Badge>
        {!q.is_active && <Badge tone="warning">{q.batch_id ? "not live" : "reserve"}</Badge>}
      </div>
      <p className="mt-3 whitespace-pre-wrap text-sm font-medium">{q.question_text}</p>

      {/* Answer key */}
      {q.question_type === "mcq" && q.options && (
        <ol className="mt-3 space-y-1 text-sm">
          {q.options.map((o, i) => {
            const correct = i === q.correct_option_index;
            return (
              <li
                key={i}
                className={cn(
                  "flex items-start gap-2 rounded-md px-2.5 py-1.5",
                  correct ? "bg-success-soft font-medium text-success" : "text-muted",
                )}
              >
                <span className="w-4 shrink-0">{"ABCDEFGH"[i]}.</span>
                <span className="flex-1 whitespace-pre-wrap">{o}</span>
                {correct && <span className="inline-flex shrink-0 items-center gap-1 text-xs"><CircleCheck aria-hidden className="size-3.5" /> Correct answer</span>}
              </li>
            );
          })}
        </ol>
      )}
      {q.question_type === "numeric" && (
        <p className="mt-3 rounded-md bg-success-soft px-2.5 py-1.5 text-sm font-medium text-success">
          Answer: {q.numeric_answer ?? "missing"}
          {q.numeric_tolerance ? ` (± ${q.numeric_tolerance})` : ""}
        </p>
      )}
      {q.explanation && (
        <div className="mt-3 rounded-md border border-border bg-surface-muted/50 p-3 text-sm">
          <p className="mb-1 text-xs font-medium text-muted">{q.question_type === "subjective" ? "Model answer / key points" : "Explanation"}</p>
          <p className="whitespace-pre-wrap">{q.explanation}</p>
        </div>
      )}

      {/* How it was checked */}
      <div className="mt-3 flex flex-wrap items-center gap-1.5 text-xs">
        <span className="text-muted">Answer checked by:</span>
        <Badge tone={q.answer_check ? "primary" : "neutral"}>
          {q.answer_check
            ? CHECK_LABEL[q.answer_check] ?? q.answer_check
            : q.generation_meta
              ? "no automatic check recorded"
              : "hand-written starter question (check the key yourself)"}
        </Badge>
        {q.generation_meta?.generator && <span className="text-muted">· generator: {q.generation_meta.generator}</span>}
      </div>
      {checks.length > 0 && (
        <ul className="mt-2 flex flex-wrap gap-1.5">
          {checks.map(([k, v]) => (
            <li key={k}>
              <Badge tone={String(v).startsWith("pass") ? "success" : "danger"} title={String(v)}>
                {k.replace(/_/g, " ")}: {String(v).startsWith("pass") ? "pass" : String(v).slice(0, 60)}
              </Badge>
            </li>
          ))}
        </ul>
      )}
      {warn.length > 0 && (
        <Alert tone="warning" className="mt-3" title="Check before approving">
          <ul className="list-disc pl-4">{warn.map((w) => <li key={w}>{w}</li>)}</ul>
        </Alert>
      )}
      <div className="mt-3"><Provenance source={q} /></div>
      <div className="mt-3 flex flex-wrap gap-2">
        <Button size="sm" variant="secondary" onClick={() => onReview("verified")} disabled={q.verification_status === "verified"}>
          <CircleCheck aria-hidden className="size-4 text-success" /> Approve
        </Button>
        <Button size="sm" variant="secondary" onClick={() => onReview("rejected")} disabled={q.verification_status === "rejected"}>
          <CircleX aria-hidden className="size-4 text-danger" /> Reject
        </Button>
        {q.verification_status === "rejected" && (
          <Button size="sm" variant="ghost" onClick={() => onReview("unverified")}>Restore</Button>
        )}
        <Button size="sm" variant="danger" className="ml-auto" onClick={onDelete}>Delete</Button>
      </div>
    </li>
  );
}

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
      <p className="mt-1 text-sm text-muted">
        Each question shows its answer key, explanation, how the answer was checked, and warnings for obvious problems. Approve when
        the question is clear and the marked answer is right; reject to hide it from candidates. Tip: filter by &quot;unverified&quot; to
        work through the review queue.
      </p>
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
              <ReviewCard key={q.id} q={q} onReview={(st) => review(q.id, st)} onDelete={() => remove(q.id)} />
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
