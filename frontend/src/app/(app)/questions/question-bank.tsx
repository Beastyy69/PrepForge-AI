"use client";

import { useSearchParams } from "next/navigation";
import { useState } from "react";
import { PracticeNotice } from "@/components/questions/practice-notice";
import { type PatternBasis, Provenance } from "@/components/questions/provenance";
import { ReportWrongAnswer } from "@/components/questions/report-answer";
import { Alert, Badge, Button, Card, EmptyState, Field, Input, LoadState, PageHeader, Select } from "@/components/ui";
import { api, errorMessage } from "@/lib/api";
import { useApi } from "@/lib/use-api";
import { CATEGORY_LABELS, label } from "@/lib/utils";

type Question = {
  id: number;
  question_text: string;
  topic: string;
  difficulty: string;
  category: string;
  question_type: string;
  options: string[] | null;
  source_type: string;
  source_url: string | null;
  verification_status: string;
  year: number | null;
  recruitment_round: string | null;
  company: { name: string; slug: string } | null;
  similar_to: string | null;
  check_summary: string | null;
  answer_check_label: string | null;
  answer_source: { title: string; url: string } | null;
  pattern_basis: PatternBasis[];
};
type Page = { items: Question[]; total: number; page: number; page_size: number };
type Company = { slug: string; name: string };

export function QuestionBank() {
  const params = useSearchParams();
  const [filters, setFilters] = useState({
    q: "",
    category: params.get("category") ?? "",
    difficulty: "",
    company: params.get("company") ?? "",
    question_type: "",
    topic: params.get("topic") ?? "",
  });
  const [page, setPage] = useState(1);
  const pageSize = 10;
  const result = useApi(
    () => api<Page>("/questions", { query: { ...filters, page, page_size: pageSize } }),
    [JSON.stringify(filters), page],
  );
  const companies = useApi(() => api<Company[]>("/companies"));

  function update(key: keyof typeof filters, value: string) {
    setFilters((f) => ({ ...f, [key]: value }));
    setPage(1);
  }

  const totalPages = result.data ? Math.max(1, Math.ceil(result.data.total / pageSize)) : 1;

  return (
    <>
      <PageHeader
        title="Question bank"
        description="Search and filter practice questions. Each question shows the public test pattern it follows and how its answer was checked."
      />
      <Card className="mb-4 grid gap-3 sm:grid-cols-2 lg:grid-cols-5">
        <Field label="Search" htmlFor="q">
          <Input id="q" type="search" placeholder="e.g. compound interest" value={filters.q} onChange={(e) => update("q", e.target.value)} />
        </Field>
        <Field label="Category" htmlFor="category">
          <Select id="category" value={filters.category} onChange={(e) => update("category", e.target.value)}>
            <option value="">All</option>
            {Object.entries(CATEGORY_LABELS).map(([k, v]) => (
              <option key={k} value={k}>{v}</option>
            ))}
          </Select>
        </Field>
        <Field label="Difficulty" htmlFor="difficulty">
          <Select id="difficulty" value={filters.difficulty} onChange={(e) => update("difficulty", e.target.value)}>
            <option value="">All</option>
            <option value="easy">Easy</option>
            <option value="medium">Medium</option>
            <option value="hard">Hard</option>
          </Select>
        </Field>
        <Field label="Company" htmlFor="company">
          <Select id="company" value={filters.company} onChange={(e) => update("company", e.target.value)}>
            <option value="">All</option>
            {companies.data?.map((c) => (
              <option key={c.slug} value={c.slug}>{c.name}</option>
            ))}
          </Select>
        </Field>
        <Field label="Type" htmlFor="qtype">
          <Select id="qtype" value={filters.question_type} onChange={(e) => update("question_type", e.target.value)}>
            <option value="">All</option>
            <option value="mcq">Multiple choice</option>
            <option value="numeric">Numeric</option>
            <option value="subjective">Interview / open</option>
          </Select>
        </Field>
      </Card>

      {filters.topic && (
        <p className="mb-3 flex items-center gap-2 text-sm">
          Topic: <Badge tone="primary">{filters.topic}</Badge>
          <button type="button" className="text-xs text-muted underline" onClick={() => update("topic", "")}>clear</button>
        </p>
      )}
      <LoadState loading={result.loading} error={result.error} onRetry={result.reload} />
      {result.data && result.data.items.length === 0 && (
        <EmptyState title="No questions match these filters">Try removing a filter or a different search term.</EmptyState>
      )}
      {result.data && result.data.items.length > 0 && (
        <>
          <p className="mb-2 text-sm text-muted" aria-live="polite">{result.data.total} questions</p>
          <ul className="space-y-3">
            {result.data.items.map((q) => (
              <QuestionCard key={q.id} q={q} />
            ))}
          </ul>
          <nav className="mt-4 flex items-center justify-between" aria-label="Pagination">
            <Button variant="secondary" size="sm" disabled={page <= 1} onClick={() => setPage(page - 1)}>Previous</Button>
            <span className="text-sm text-muted">Page {page} of {totalPages}</span>
            <Button variant="secondary" size="sm" disabled={page >= totalPages} onClick={() => setPage(page + 1)}>Next</Button>
          </nav>
        </>
      )}
      <PracticeNotice />
    </>
  );
}

type Reveal = { explanation: string | null; correct_option_index: number | null; numeric_answer: number | null };

function QuestionCard({ q }: { q: Question }) {
  const [selected, setSelected] = useState<number | null>(null);
  const [numeric, setNumeric] = useState("");
  const [result, setResult] = useState<{ is_correct: boolean } | null>(null);
  const [reveal, setReveal] = useState<Reveal | null>(null);
  const [hint, setHint] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const objective = q.question_type === "mcq" || q.question_type === "numeric";

  async function check() {
    setError(null);
    try {
      const body = q.question_type === "mcq" ? { selected_option: selected } : { numeric_response: Number(numeric) };
      setResult(await api(`/questions/${q.id}/check`, { method: "POST", body }));
      setReveal(await api<Reveal>(`/questions/${q.id}/answer`));
    } catch (e) {
      setError(errorMessage(e));
    }
  }

  // Subjective: key points (there is nothing to check). Objective: a hint only - never the answer.
  async function show() {
    try {
      setReveal(await api<Reveal>(`/questions/${q.id}/answer`));
    } catch (e) {
      setError(errorMessage(e));
    }
  }

  async function showHint() {
    try {
      setHint((await api<{ hint: string }>(`/questions/${q.id}/hint`)).hint);
    } catch (e) {
      setError(errorMessage(e));
    }
  }

  return (
    <li>
      <Card>
        <div className="mb-2 flex flex-wrap gap-1.5">
          <Badge tone="primary">{label(CATEGORY_LABELS, q.category)}</Badge>
          <Badge>{q.topic}</Badge>
          <Badge>{q.difficulty}</Badge>
          {q.company && <Badge>{q.company.name} practice</Badge>}
        </div>
        <p className="whitespace-pre-wrap font-medium">{q.question_text}</p>
        {q.question_type === "mcq" && q.options && (
          <fieldset className="mt-3 space-y-1.5">
            <legend className="sr-only">Options</legend>
            {q.options.map((opt, i) => (
              <label key={i} className="flex cursor-pointer items-center gap-2 rounded-md border border-border px-3 py-2 text-sm hover:bg-surface-muted">
                <input type="radio" name={`q-${q.id}`} checked={selected === i} disabled={result !== null}
                  onChange={() => setSelected(i)} />
                {opt}
                {reveal?.correct_option_index === i && <Badge tone="success" className="ml-auto">Correct answer</Badge>}
              </label>
            ))}
          </fieldset>
        )}
        {q.question_type === "numeric" && (
          <div className="mt-3 max-w-xs">
            <Input aria-label="Your answer" inputMode="decimal" value={numeric} disabled={result !== null}
              onChange={(e) => setNumeric(e.target.value)} />
          </div>
        )}
        <div className="mt-3 flex flex-wrap items-center gap-2">
          {objective && (
            <Button size="sm" onClick={check}
              disabled={result !== null || (q.question_type === "mcq" ? selected === null : numeric === "")}>
              Check answer
            </Button>
          )}
          {objective ? (
            !result && (
              <Button size="sm" variant="secondary" onClick={showHint} disabled={hint !== null}>
                Hint
              </Button>
            )
          ) : (
            <Button size="sm" variant="secondary" onClick={show}>Show key points</Button>
          )}
          {result && <Badge tone={result.is_correct ? "success" : "danger"}>{result.is_correct ? "Correct" : "Incorrect"}</Badge>}
        </div>
        {error && <Alert tone="danger" className="mt-3">{error}</Alert>}
        {hint && !reveal && (
          <div className="mt-3 rounded-md border border-border p-3 text-sm">
            <span className="font-medium">Hint: </span>{hint}
          </div>
        )}
        {reveal && (
          <div className="mt-3 rounded-md bg-surface-muted p-3 text-sm">
            {reveal.numeric_answer != null && <p className="font-medium">Answer: {reveal.numeric_answer}</p>}
            <p>{reveal.explanation ?? "No explanation available."}</p>
          </div>
        )}
        <div className="mt-3">
          <Provenance source={q} />
        </div>
        {(q.question_type === "mcq" || q.question_type === "numeric") && (
          <div className="mt-2">
            <ReportWrongAnswer endpoint={`/questions/${q.id}/report`} />
          </div>
        )}
      </Card>
    </li>
  );
}
