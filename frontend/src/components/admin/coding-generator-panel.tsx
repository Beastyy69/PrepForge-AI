"use client";

// Admin: AI se DSA coding problem banao. Sab programs sandbox me chalte hain; pass ho to DRAFT save hota hai.
// Draft ko preview karke publish ya delete karo.

import Link from "next/link";
import { useEffect, useState } from "react";
import { CheckCircle2, Code2, ExternalLink, Loader2, Trash2, XCircle } from "lucide-react";
import { Alert, Badge, Button, Card, CardTitle, Field, Input, LoadState, Select } from "@/components/ui";
import { api, errorMessage } from "@/lib/api";
import { useApi } from "@/lib/use-api";
import { formatDate } from "@/lib/utils";

type Options = { topics: string[]; ai_ready: boolean; sandbox_ready: boolean; published: number; drafts: number; authentic: number; ai_generated: number };
type Job = { id: string; status: "queued" | "running" | "finished" | "failed"; requested: number; saved: string[]; rejected: string[]; log: string[]; error: string | null };
type Draft = {
  slug: string;
  title: string;
  difficulty: string;
  topic: string;
  created_at: string;
  published: boolean;
  tests: number;
  checks: { hidden_tests?: number; public_tests?: number; brute_force_compared?: number; sandbox?: string };
};

export function CodingGeneratorPanel() {
  const options = useApi(() => api<Options>("/admin/generators/coding"));
  const drafts = useApi(() => api<Draft[]>("/admin/generators/coding/drafts"));
  const [topic, setTopic] = useState("Arrays");
  const [difficulty, setDifficulty] = useState("medium");
  const [count, setCount] = useState(1);
  const [job, setJob] = useState<Job | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState<string | null>(null);

  // Job chal raha ho to har 3 second me progress lao
  useEffect(() => {
    if (!job || job.status === "finished" || job.status === "failed") return;
    const t = setTimeout(async () => {
      try {
        const next = await api<Job>(`/admin/generators/coding/jobs/${job.id}`);
        setJob(next);
        if (next.saved.length !== job.saved.length || next.status === "finished") {
          drafts.reload();
          options.reload();
        }
      } catch (e) {
        setError(errorMessage(e));
      }
    }, 3000);
    return () => clearTimeout(t);
  }, [job, drafts, options]);

  async function start() {
    setError(null);
    try {
      setJob(await api<Job>("/admin/generators/coding/jobs", { method: "POST", body: { topic, difficulty, count } }));
    } catch (e) {
      setError(errorMessage(e));
    }
  }

  async function act(slug: string, action: "publish" | "unpublish" | "delete") {
    if (action === "delete" && !window.confirm("Delete this generated problem and its tests?")) return;
    setBusy(slug);
    setError(null);
    try {
      if (action === "delete") await api(`/admin/generators/coding/problems/${slug}`, { method: "DELETE" });
      else await api(`/admin/generators/coding/problems/${slug}/${action}`, { method: "POST" });
      drafts.reload();
      options.reload();
    } catch (e) {
      setError(errorMessage(e));
    } finally {
      setBusy(null);
    }
  }

  const running = job && (job.status === "queued" || job.status === "running");
  const o = options.data;

  return (
    <Card>
      <CardTitle className="flex items-center gap-2"><Code2 className="h-4 w-4 text-primary" aria-hidden /> Generate coding problems (DSA)</CardTitle>
      <p className="mt-1 text-sm text-muted">
        The AI writes an original problem with three Python programs: a reference solution, a brute-force solution and a test
        generator. All three run in the code sandbox, never on this server. A problem is saved only if the generator makes 40+ valid
        inputs, the solution runs on every one, and the brute force gives exactly the same answer on every small input. It is saved
        as a draft: preview it, then publish it to the coding library. About 1-2 minutes per problem.
      </p>
      {o && (
        <p className="mt-2 text-xs text-muted">
          Library: {o.published} published ({o.authentic} authentic · {o.ai_generated} AI-generated) · {o.drafts} drafts waiting for review
        </p>
      )}
      {o && !o.ai_ready && <Alert tone="warning" className="mt-3">Needs the NVIDIA model: set LLM_PROVIDER=nvidia and NVIDIA_API_KEY in the backend .env.</Alert>}
      {o && !o.sandbox_ready && <Alert tone="warning" className="mt-3">Needs a code runner (Wandbox or Judge0) to verify problems.</Alert>}

      <div className="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-4 lg:items-end">
        <Field label="Topic" htmlFor="cg-topic">
          <Select id="cg-topic" value={topic} onChange={(e) => setTopic(e.target.value)}>
            {o?.topics.map((t) => <option key={t} value={t}>{t}</option>)}
          </Select>
        </Field>
        <Field label="Difficulty" htmlFor="cg-diff">
          <Select id="cg-diff" value={difficulty} onChange={(e) => setDifficulty(e.target.value)}>
            <option value="easy">Easy</option>
            <option value="medium">Medium</option>
            <option value="hard">Hard</option>
          </Select>
        </Field>
        <Field label="How many (1-3)" htmlFor="cg-count">
          <Input id="cg-count" type="number" min={1} max={3} value={count} onChange={(e) => setCount(Math.max(1, Math.min(3, Number(e.target.value))))} />
        </Field>
        <Button onClick={start} disabled={!o?.ai_ready || !o?.sandbox_ready || !!running} loading={!!running}>
          {running ? "Generating..." : "Generate"}
        </Button>
      </div>
      {error && <Alert tone="danger" className="mt-3">{error}</Alert>}

      {job && (
        <div className="mt-4 rounded-lg border border-border p-4">
          <div className="flex flex-wrap items-center gap-2 text-sm">
            {running ? <Loader2 className="h-4 w-4 animate-spin" aria-hidden /> : job.status === "finished" ? <CheckCircle2 className="h-4 w-4 text-success" aria-hidden /> : <XCircle className="h-4 w-4 text-danger" aria-hidden />}
            <span className="font-medium capitalize">{job.status}</span>
            <span className="text-muted">· saved {job.saved.length}/{job.requested} · rejected {job.rejected.length}</span>
          </div>
          {job.error && <Alert tone="danger" className="mt-2">{job.error}</Alert>}
          <pre className="mt-2 max-h-40 overflow-auto rounded bg-surface-muted p-2 text-xs" aria-live="polite">{job.log.join("\n") || "Starting..."}</pre>
        </div>
      )}

      <h3 className="mt-6 text-sm font-semibold">Generated problems</h3>
      <LoadState loading={drafts.loading} error={drafts.error} onRetry={drafts.reload} />
      {drafts.data?.length === 0 && <p className="mt-2 text-sm text-muted">Nothing generated yet.</p>}
      <ul className="mt-2 divide-y divide-border">
        {drafts.data?.map((d) => (
          <li key={d.slug} className="flex flex-wrap items-center gap-2 py-3 text-sm">
            <div className="min-w-0 flex-1">
              <div className="flex flex-wrap items-center gap-2">
                <span className="font-medium">{d.title}</span>
                <Badge tone={d.published ? "success" : "warning"}>{d.published ? "published" : "draft"}</Badge>
                <Badge>{d.topic}</Badge>
                <span className="text-xs capitalize text-muted">{d.difficulty}</span>
              </div>
              <p className="mt-0.5 text-xs text-muted">
                {d.tests} tests ({d.checks.public_tests ?? "?"} public, {d.checks.hidden_tests ?? "?"} hidden) · brute force agreed on{" "}
                {d.checks.brute_force_compared ?? "?"} inputs · {formatDate(d.created_at)}
              </p>
            </div>
            <Link href={`/coding/problem?slug=${encodeURIComponent(d.slug)}`} target="_blank" className="inline-flex items-center gap-1 text-xs text-primary hover:underline">
              Preview <ExternalLink aria-hidden className="size-3" />
            </Link>
            {d.published ? (
              <Button size="sm" variant="ghost" loading={busy === d.slug} onClick={() => act(d.slug, "unpublish")}>Unpublish</Button>
            ) : (
              <Button size="sm" variant="secondary" loading={busy === d.slug} onClick={() => act(d.slug, "publish")}>Publish</Button>
            )}
            <Button size="sm" variant="ghost" aria-label={`Delete ${d.title}`} onClick={() => act(d.slug, "delete")}>
              <Trash2 aria-hidden className="size-4" />
            </Button>
          </li>
        ))}
      </ul>
    </Card>
  );
}
