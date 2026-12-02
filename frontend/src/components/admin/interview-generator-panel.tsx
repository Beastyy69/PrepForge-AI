"use client";

// Admin: interview questions generate karo (alag interview bank). Naye AI questions category ke reserve me jaate hain;
// agla batch (90% use pe, ya "New batch") inhe pehle leta hai.

import { useState } from "react";
import { MessagesSquare, Trash2 } from "lucide-react";
import { Alert, Badge, Button, Card, CardTitle, Field, Input, LoadState, Select } from "@/components/ui";
import { api, errorMessage } from "@/lib/api";
import { useApi } from "@/lib/use-api";

type Options = {
  categories: string[];
  ai_ready: boolean;
  report: { category: string; batch_number: number | null; ai: number; authentic: number; used: number; size: number; reserve_ai: number; reserve_authentic: number }[];
};
type Q = {
  id: number;
  topic: string;
  difficulty: string;
  origin?: string;
  question_text: string;
  key_points: string | null;
  source_name?: string | null;
  source_url?: string | null;
  generated_by: string | null;
  status: string;
  times_used?: number;
};

const LABEL: Record<string, string> = {
  technical: "Technical",
  hr: "HR",
  behavioural: "Behavioural",
  managerial: "Managerial",
  ui_ux_design: "UI/UX design",
};

export function InterviewGeneratorPanel() {
  const options = useApi(() => api<Options>("/admin/generators/interview"));
  const [category, setCategory] = useState("technical");
  const [count, setCount] = useState(5);
  const [view, setView] = useState("reserve");
  const list = useApi(() => api<Q[]>("/admin/generators/interview/questions", { query: { category, status: view } }), [category, view]);
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState<{ tone: "success" | "danger" | "info"; text: string } | null>(null);

  async function generate() {
    setBusy(true);
    setMsg(null);
    try {
      const r = await api<{ generator: string; created: Q[] }>("/admin/generators/interview", { method: "POST", body: { category, count } });
      setMsg({
        tone: r.created.length ? "success" : "info",
        text: r.created.length
          ? `${r.created.length} new ${LABEL[category]} questions added to the reserve (${r.generator === "nvidia-llm" ? "NVIDIA model" : "AI-written library"}).`
          : "No new questions: everything generated was a duplicate of an existing question. Try again.",
      });
      setView("reserve");
      list.reload();
      options.reload();
    } catch (e) {
      setMsg({ tone: "danger", text: errorMessage(e) });
    } finally {
      setBusy(false);
    }
  }

  async function remove(q: Q) {
    if (!window.confirm("Remove this question? Never-asked questions are deleted; asked ones are retired.")) return;
    try {
      await api(`/admin/generators/interview/questions/${q.id}`, { method: "DELETE" });
      list.reload();
      options.reload();
    } catch (e) {
      setMsg({ tone: "danger", text: errorMessage(e) });
    }
  }

  const row = options.data?.report.find((r) => r.category === category);

  return (
    <Card>
      <CardTitle className="flex items-center gap-2"><MessagesSquare className="h-4 w-4 text-primary" aria-hidden /> Generate interview questions</CardTitle>
      <p className="mt-1 text-sm text-muted">
        For the mock-interview bank (separate from the MCQ question bank). New AI questions go into the type&apos;s reserve. Each type keeps an
        active batch of 60% AI-generated and 40% authentic questions; the next batch (built automatically at 90% usage) takes reserve
        questions first. Duplicates of existing questions are skipped.
      </p>
      {options.data && !options.data.ai_ready && (
        <Alert tone="info" className="mt-3">No NVIDIA key: questions come from the built-in AI-written library until it runs out.</Alert>
      )}

      <div className="mt-4 grid gap-3 sm:grid-cols-3 sm:items-end">
        <Field label="Interview type" htmlFor="ig-cat">
          <Select id="ig-cat" value={category} onChange={(e) => setCategory(e.target.value)}>
            {options.data?.categories.map((c) => <option key={c} value={c}>{LABEL[c] ?? c}</option>)}
          </Select>
        </Field>
        <Field label="How many (1-20)" htmlFor="ig-count">
          <Input id="ig-count" type="number" min={1} max={20} value={count} onChange={(e) => setCount(Math.max(1, Math.min(20, Number(e.target.value))))} />
        </Field>
        <Button onClick={generate} loading={busy}>{busy ? "Generating..." : "Generate"}</Button>
      </div>
      {row && (
        <p className="mt-2 text-xs text-muted">
          {LABEL[category]}: batch #{row.batch_number} ({row.ai} AI : {row.authentic} authentic), {row.used}/{row.size} used · reserve{" "}
          {row.reserve_ai} AI, {row.reserve_authentic} authentic
        </p>
      )}
      {msg && <Alert tone={msg.tone} className="mt-3">{msg.text}</Alert>}

      <div className="mt-6 flex flex-wrap items-center gap-2">
        <h3 className="text-sm font-semibold">{LABEL[category]} questions</h3>
        <Select aria-label="Show" className="ml-auto h-8 w-auto py-0 text-sm" value={view} onChange={(e) => setView(e.target.value)}>
          <option value="reserve">Reserve (waiting for next batch)</option>
          <option value="active">Active batch</option>
          <option value="retired">Retired (used)</option>
        </Select>
      </div>
      <LoadState loading={list.loading} error={list.error} onRetry={list.reload} />
      {list.data?.length === 0 && <p className="mt-2 text-sm text-muted">No questions here.</p>}
      <ul className="mt-2 divide-y divide-border">
        {list.data?.map((q) => (
          <li key={q.id} className="flex gap-3 py-3 text-sm">
            <div className="min-w-0 flex-1">
              <div className="flex flex-wrap items-center gap-1.5">
                <Badge tone={q.origin === "authentic" ? "primary" : "warning"}>{q.origin === "authentic" ? "Authentic" : "AI-generated"}</Badge>
                <Badge>{q.topic}</Badge>
                <span className="text-xs capitalize text-muted">{q.difficulty}</span>
                {q.times_used ? <span className="text-xs text-muted">· asked {q.times_used}×</span> : null}
              </div>
              <p className="mt-1 font-medium">{q.question_text}</p>
              {q.key_points && <p className="mt-1 text-xs text-muted">Key points: {q.key_points}</p>}
              {q.source_url && (
                <a href={q.source_url} target="_blank" rel="noreferrer" className="mt-1 inline-block text-xs text-primary hover:underline">{q.source_name ?? "Source"}</a>
              )}
            </div>
            <Button size="sm" variant="ghost" aria-label="Remove question" onClick={() => remove(q)}>
              <Trash2 aria-hidden className="size-4" />
            </Button>
          </li>
        ))}
      </ul>
    </Card>
  );
}
