"use client";

import { useState } from "react";
import { GeneratorPanel } from "@/components/admin/generator-panel";
import { ReportsPanel } from "@/components/admin/reports-panel";
import { Alert, Button, Card, CardTitle, Field, Input, PageHeader, Select, Textarea } from "@/components/ui";
import { api, errorMessage } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { useApi } from "@/lib/use-api";
import { CATEGORY_LABELS, SOURCE_LABELS } from "@/lib/utils";

export default function AdminPage() {
  const { user } = useAuth();
  const status = useApi(() => (user?.role === "admin" ? api<Record<string, unknown>>("/retrieval/status") : Promise.resolve(null)), [user?.role]);
  const companies = useApi(() => api<{ id: number; name: string }[]>("/companies"));
  const [msg, setMsg] = useState<{ tone: "success" | "danger"; text: string } | null>(null);
  const [busy, setBusy] = useState(false);
  const [qtype, setQtype] = useState("mcq");

  if (user?.role !== "admin") return <Alert tone="danger" title="Administrator access required" />;

  async function reindex() {
    setBusy(true);
    try {
      const r = await api<{ indexed: number }>("/retrieval/reindex", { method: "POST" });
      setMsg({ tone: "success", text: `Re-indexed ${r.indexed} questions.` });
      status.reload();
    } catch (e) {
      setMsg({ tone: "danger", text: errorMessage(e) });
    } finally {
      setBusy(false);
    }
  }

  async function createQuestion(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const f = new FormData(e.currentTarget);
    const str = (k: string) => (f.get(k) ? String(f.get(k)) : null);
    const body: Record<string, unknown> = {
      question_text: str("question_text"),
      topic: str("topic"),
      difficulty: str("difficulty"),
      category: str("category"),
      question_type: qtype,
      source_type: str("source_type"),
      source_url: str("source_url"),
      source_name: str("source_name"),
      explanation: str("explanation"),
      company_id: str("company_id") ? Number(str("company_id")) : null,
    };
    if (qtype === "mcq") {
      body.options = String(f.get("options") ?? "").split("\n").map((s) => s.trim()).filter(Boolean);
      body.correct_option_index = Number(f.get("correct")) - 1;
    }
    if (qtype === "numeric") {
      body.numeric_answer = Number(f.get("numeric_answer"));
      body.numeric_tolerance = Number(f.get("tolerance") || 0.01);
    }
    try {
      const q = await api<{ id: number }>("/questions", { method: "POST", body });
      setMsg({ tone: "success", text: `Question #${q.id} created.` });
      e.currentTarget.reset();
    } catch (err) {
      setMsg({ tone: "danger", text: errorMessage(err) });
    }
  }

  return (
    <>
      <PageHeader title="Admin" description="Manage the question bank and retrieval index." />
      {msg && <Alert tone={msg.tone} className="mb-4">{msg.text}</Alert>}
      <div className="grid gap-4 lg:grid-cols-3">
        <ReportsPanel />
        <GeneratorPanel />
        <Card>
          <CardTitle>Vector index</CardTitle>
          <pre className="mt-2 overflow-x-auto rounded bg-surface-muted p-2 text-xs">{JSON.stringify(status.data, null, 2)}</pre>
          <Button size="sm" className="mt-3" loading={busy} onClick={reindex}>Rebuild index</Button>
        </Card>
        <Card className="lg:col-span-2">
          <CardTitle>Add a question</CardTitle>
          <form onSubmit={createQuestion} className="mt-3 grid gap-3 sm:grid-cols-2">
            <div className="sm:col-span-2"><Field label="Question" htmlFor="qt"><Textarea id="qt" name="question_text" required maxLength={4000} /></Field></div>
            <Field label="Topic" htmlFor="topic"><Input id="topic" name="topic" required maxLength={100} /></Field>
            <Field label="Category" htmlFor="cat">
              <Select id="cat" name="category">{Object.entries(CATEGORY_LABELS).map(([k, v]) => <option key={k} value={k}>{v}</option>)}</Select>
            </Field>
            <Field label="Type" htmlFor="type">
              <Select id="type" value={qtype} onChange={(e) => setQtype(e.target.value)}>
                <option value="mcq">MCQ</option><option value="numeric">Numeric</option><option value="subjective">Subjective</option>
              </Select>
            </Field>
            <Field label="Difficulty" htmlFor="diff">
              <Select id="diff" name="difficulty"><option>easy</option><option>medium</option><option>hard</option></Select>
            </Field>
            {qtype === "mcq" && (
              <>
                <Field label="Options (one per line)" htmlFor="opts"><Textarea id="opts" name="options" required className="min-h-20" /></Field>
                <Field label="Correct option number" htmlFor="correct"><Input id="correct" name="correct" type="number" min={1} required /></Field>
              </>
            )}
            {qtype === "numeric" && (
              <>
                <Field label="Answer" htmlFor="na"><Input id="na" name="numeric_answer" type="number" step="any" required /></Field>
                <Field label="Tolerance" htmlFor="tol"><Input id="tol" name="tolerance" type="number" step="any" defaultValue="0.01" /></Field>
              </>
            )}
            <Field label="Source type" htmlFor="src" hint="Authentic = original wording tied to a credible public source. Never claim a question was asked.">
              <Select id="src" name="source_type">
                {["ai_generated", "authentic"].map((k) => <option key={k} value={k}>{SOURCE_LABELS[k]}</option>)}
              </Select>
            </Field>
            <Field label="Source URL (required for authentic)" htmlFor="url"><Input id="url" name="source_url" type="url" /></Field>
            <Field label="Source name" htmlFor="sname"><Input id="sname" name="source_name" maxLength={200} /></Field>
            <Field label="Company" htmlFor="co">
              <Select id="co" name="company_id" required><option value="">Choose a company</option>{companies.data?.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}</Select>
            </Field>
            <div className="sm:col-span-2"><Field label="Explanation / key points" htmlFor="exp"><Textarea id="exp" name="explanation" maxLength={8000} /></Field></div>
            <Button type="submit" className="sm:col-span-2 sm:justify-self-start">Create question</Button>
          </form>
        </Card>
      </div>
    </>
  );
}
