"use client";

// Admin: company-style questions generate karna + har generated question ko review (approve/reject).
// Maths topics template se (answer code calculate karta hai), baaki NVIDIA AI se + 2 independent checks.

import { CheckCircle2, Loader2, Sparkles, XCircle } from "lucide-react";
import { useEffect, useState } from "react";
import { Alert, Badge, Button, Card, CardTitle, Field, Input, Select } from "@/components/ui";
import { api, errorMessage } from "@/lib/api";
import { useApi } from "@/lib/use-api";

type Company = { slug: string; name: string };
type TopicRow = { topic: string; method: "template" | "ai" | "code"; available: boolean; questions: number };
type Topics = { test_name: string | null; ai_ready: boolean; sections: { name: string; topics: TopicRow[] }[] };
type Job = {
  id: string;
  status: "queued" | "running" | "finished" | "failed";
  method: string | null;
  requested: number;
  saved_ids: number[];
  rejected: { question: string; reason: string }[];
  log: string[];
  error: string | null;
};
type GeneratedQuestion = {
  id: number;
  question_text: string;
  options: string[] | null;
  correct_option_index: number | null;
  explanation: string | null;
  similar_to: string | null;
  verification_status: string;
  generation_meta: { generator: string; checks: Record<string, string> } | null;
};

export function GeneratorPanel() {
  const companies = useApi(() => api<Company[]>("/companies"));
  const [company, setCompany] = useState("tcs");
  const topics = useApi(() => api<Topics>("/admin/generation/topics", { query: { company } }), [company]);
  const [topic, setTopic] = useState("");
  const [difficulty, setDifficulty] = useState("medium");
  const [count, setCount] = useState(5);
  const [job, setJob] = useState<Job | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [questions, setQuestions] = useState<GeneratedQuestion[]>([]);

  const allTopics = topics.data?.sections.flatMap((s) => s.topics.map((t) => ({ ...t, section: s.name }))) ?? [];
  const selected = allTopics.find((t) => t.topic === topic);

  // Job chal raha ho to har 3 second me progress lao
  useEffect(() => {
    if (!job || job.status === "finished" || job.status === "failed") return;
    const t = setTimeout(async () => {
      try {
        setJob(await api<Job>(`/admin/generation/jobs/${job.id}`));
      } catch (e) {
        setError(errorMessage(e));
      }
    }, 3000);
    return () => clearTimeout(t);
  }, [job]);

  // Job khatam -> saved questions review ke liye lao
  useEffect(() => {
    if (job?.status !== "finished" || !job.saved_ids.length) return;
    Promise.all(job.saved_ids.map((id) => api<GeneratedQuestion>(`/questions/${id}/answer`)))
      .then(setQuestions)
      .catch((e) => setError(errorMessage(e)));
    topics.reload();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [job?.status]);

  async function start() {
    setError(null);
    setQuestions([]);
    try {
      setJob(await api<Job>("/admin/generation/jobs", { method: "POST", body: { company, topic, difficulty, count } }));
    } catch (e) {
      setError(errorMessage(e));
    }
  }

  async function review(id: number, status: "verified" | "rejected") {
    try {
      const updated = await api<GeneratedQuestion>(`/questions/${id}/review`, { method: "PATCH", body: { verification_status: status } });
      setQuestions((qs) => qs.map((q) => (q.id === id ? { ...q, verification_status: updated.verification_status } : q)));
    } catch (e) {
      setError(errorMessage(e));
    }
  }

  const running = job && (job.status === "queued" || job.status === "running");

  return (
    <Card className="lg:col-span-3">
      <CardTitle className="flex items-center gap-2"><Sparkles className="h-4 w-4 text-primary" aria-hidden /> Generate company-style questions</CardTitle>
      <p className="mt-1 text-sm text-muted">
        Maths topics use templates (answers calculated exactly by code). Code-output topics are run in the code sandbox and the
        real output is the key. Other topics use the NVIDIA model: a matching published source wins; otherwise it is saved only
        if independent AI solves agree. Questions go live after these checks. Aim for 50+ per company topic.
      </p>
      {topics.data && !topics.data.ai_ready && (
        <Alert tone="warning" className="mt-3">AI topics are disabled: set LLM_PROVIDER=nvidia and NVIDIA_API_KEY in the backend .env.</Alert>
      )}

      <div className="mt-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-5 lg:items-end">
        <Field label="Company" htmlFor="g-company">
          <Select id="g-company" value={company} onChange={(e) => { setCompany(e.target.value); setTopic(""); }}>
            {companies.data?.map((c) => <option key={c.slug} value={c.slug}>{c.name}</option>)}
          </Select>
        </Field>
        <Field label="Topic" htmlFor="g-topic">
          <Select id="g-topic" value={topic} onChange={(e) => setTopic(e.target.value)}>
            <option value="">Choose...</option>
            {topics.data?.sections.map((s, i, all) => (
              <optgroup key={s.name} label={s.name}>
                {/* A topic in two sections (e.g. Number system) is the same generator: list it once. */}
                {s.topics.filter((t) => !all.slice(0, i).some((p) => p.topics.some((x) => x.topic === t.topic))).map((t) => (
                  <option key={t.topic} value={t.topic} disabled={!t.available}>
                    {t.topic} · {t.method === "template" ? "template" : t.method === "code" ? "code (sandbox)" : "AI"} · {t.questions} saved
                  </option>
                ))}
              </optgroup>
            ))}
          </Select>
        </Field>
        <Field label="Difficulty" htmlFor="g-diff">
          <Select id="g-diff" value={difficulty} onChange={(e) => setDifficulty(e.target.value)}>
            <option value="easy">Easy</option>
            <option value="medium">Medium</option>
            <option value="hard">Hard</option>
          </Select>
        </Field>
        <Field label="How many" htmlFor="g-count" hint={selected?.method !== "template" && selected ? "AI: ~30-60 s per question (checks included)" : undefined}>
          <Input id="g-count" type="number" min={1} max={60} value={count} onChange={(e) => setCount(Number(e.target.value))} />
        </Field>
        <Button onClick={start} disabled={!topic || !!running} loading={!!running}>
          {running ? "Generating..." : "Generate"}
        </Button>
      </div>
      {selected && topics.data && (
        <p className="mt-2 text-xs text-muted">Label on each question: <Badge>Similar type: {topics.data.test_name} · {selected.topic}</Badge></p>
      )}
      {error && <Alert tone="danger" className="mt-3">{error}</Alert>}

      {job && (
        <div className="mt-4 rounded-lg border border-border p-4">
          <div className="flex flex-wrap items-center gap-2 text-sm">
            {running ? <Loader2 className="h-4 w-4 animate-spin" aria-hidden /> : job.status === "finished" ? <CheckCircle2 className="h-4 w-4 text-success" aria-hidden /> : <XCircle className="h-4 w-4 text-danger" aria-hidden />}
            <span className="font-medium capitalize">{job.status}</span>
            <span className="text-muted">· saved {job.saved_ids.length}/{job.requested} · rejected {job.rejected.length}</span>
            {job.method && <Badge>{job.method}</Badge>}
          </div>
          {job.error && <Alert tone="danger" className="mt-2">{job.error}</Alert>}
          <pre className="mt-2 max-h-36 overflow-auto rounded bg-surface-muted p-2 text-xs" aria-live="polite">{job.log.join("\n") || "Starting..."}</pre>
          {job.rejected.length > 0 && (
            <details className="mt-2 text-sm">
              <summary className="cursor-pointer text-muted">Rejected by checks ({job.rejected.length}) - not saved</summary>
              <ul className="mt-2 space-y-1">
                {job.rejected.map((r, i) => (
                  <li key={i} className="rounded bg-danger-soft p-2 text-xs"><strong>{r.reason}</strong><br />{r.question}</li>
                ))}
              </ul>
            </details>
          )}
        </div>
      )}

      {questions.length > 0 && (
        <div className="mt-4 space-y-3">
          <h3 className="text-sm font-semibold">Review saved questions</h3>
          {questions.map((q) => (
            <div key={q.id} className="rounded-lg border border-border p-4 text-sm">
              <div className="flex flex-wrap items-center gap-2">
                <Badge>#{q.id}</Badge>
                <Badge tone={q.verification_status === "verified" ? "success" : q.verification_status === "rejected" ? "danger" : "neutral"}>
                  {q.verification_status === "unverified" ? "auto-checked, not reviewed" : q.verification_status}
                </Badge>
                <span className="text-xs text-muted">{q.generation_meta?.generator}</span>
              </div>
              <p className="mt-2 whitespace-pre-wrap font-medium">{q.question_text}</p>
              <ol className="mt-2 space-y-1">
                {q.options?.map((o, i) => (
                  <li key={i} className={i === q.correct_option_index ? "rounded bg-success-soft px-2 py-0.5 font-medium" : "px-2"}>
                    {"ABCD"[i]}. {o}
                  </li>
                ))}
              </ol>
              <p className="mt-2 text-muted">{q.explanation}</p>
              <ul className="mt-2 flex flex-wrap gap-1.5">
                {Object.entries(q.generation_meta?.checks ?? {}).map(([k, v]) => (
                  <li key={k}><Badge tone={v.startsWith("pass") ? "success" : "danger"}>{k.replace(/_/g, " ")}: {v.startsWith("pass") ? "pass" : v}</Badge></li>
                ))}
              </ul>
              <div className="mt-3 flex gap-2">
                <Button size="sm" variant="secondary" onClick={() => review(q.id, "verified")} disabled={q.verification_status === "verified"}>Approve</Button>
                <Button size="sm" variant="ghost" onClick={() => review(q.id, "rejected")} disabled={q.verification_status === "rejected"}>Reject (hide)</Button>
              </div>
            </div>
          ))}
        </div>
      )}
    </Card>
  );
}
