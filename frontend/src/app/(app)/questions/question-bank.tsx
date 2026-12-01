"use client";

import { CheckCircle2, Lightbulb, Shuffle, X, XCircle } from "lucide-react";
import { useSearchParams } from "next/navigation";
import { useEffect, useRef, useState } from "react";
import { PracticeNotice } from "@/components/questions/practice-notice";
import { type PatternBasis, Provenance } from "@/components/questions/provenance";
import { ReportWrongAnswer } from "@/components/questions/report-answer";
import { Alert, Badge, Button, Card, EmptyState, Field, Input, LinkButton, LoadState, PageHeader, Select, Skeleton, Textarea } from "@/components/ui";
import { api, errorMessage } from "@/lib/api";
import { useApi } from "@/lib/use-api";
import { CATEGORY_LABELS, cn, label } from "@/lib/utils";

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
  seen?: boolean;
  last_result?: boolean | null;
};
type Page = { items: Question[]; total: number; page: number; page_size: number };
type Company = { slug: string; name: string };

const EMPTY_FILTERS = { q: "", category: "", difficulty: "", company: "", question_type: "", topic: "" };
const DIFFICULTY_TONE = { easy: "success", medium: "warning", hard: "danger" } as const;

/** New random seed: the server shuffles the question set (and option order) with it. */
function newShuffleSeed() {
  return Math.floor(Math.random() * 2 ** 31);
}

/** `value`, but only after it stopped changing for `ms` (no request per keystroke). */
function useDebounced<T>(value: T, ms = 300) {
  const [debounced, setDebounced] = useState(value);
  useEffect(() => {
    const t = setTimeout(() => setDebounced(value), ms);
    return () => clearTimeout(t);
  }, [value, ms]);
  return debounced;
}

export function QuestionBank() {
  const params = useSearchParams();
  const [filters, setFilters] = useState({
    ...EMPTY_FILTERS,
    category: params.get("category") ?? "",
    company: params.get("company") ?? "",
    topic: params.get("topic") ?? "",
  });
  const [page, setPage] = useState(1);
  // A fresh seed on every visit, so the bank is reshuffled each time (stable while paging through this visit).
  const [shuffle, setShuffle] = useState(newShuffleSeed);
  const pageSize = 10;
  const search = useDebounced(filters.q);
  const query = { ...filters, q: search };
  const result = useApi(
    () => api<Page>("/questions", { query: { ...query, page, page_size: pageSize, shuffle } }),
    [JSON.stringify(query), page, shuffle],
  );
  const companies = useApi(() => api<Company[]>("/companies"));
  const listTop = useRef<HTMLDivElement>(null);

  function update(key: keyof typeof filters, value: string) {
    setFilters((f) => ({ ...f, [key]: value }));
    setPage(1);
  }

  function goTo(next: number) {
    setPage(next);
    listTop.current?.scrollIntoView({ behavior: "smooth", block: "start" });
  }

  function reshuffle() {
    setShuffle(newShuffleSeed());
    setPage(1);
  }

  const totalPages = result.data ? Math.max(1, Math.ceil(result.data.total / pageSize)) : 1;
  const activeFilters = Object.entries(filters).filter(([, v]) => v !== "").length;
  const firstLoad = result.loading && !result.data;
  const refreshing = result.loading && !!result.data;

  return (
    <>
      <PageHeader
        title="Question bank"
        description="Search and filter practice questions. Questions you haven't seen yet come first; your answers here count in Analytics."
        actions={
          <Button variant="secondary" onClick={reshuffle} disabled={result.loading} title="Get a new random set of questions">
            <Shuffle className="h-4 w-4" aria-hidden /> Shuffle
          </Button>
        }
      />

      <div className="no-scrollbar -mx-1 mb-3 flex gap-2 overflow-x-auto px-1 pb-1" role="group" aria-label="Quick category filter">
        {[["", "All"], ...Object.entries(CATEGORY_LABELS)].map(([k, v]) => (
          <button
            key={k || "all"}
            type="button"
            aria-pressed={filters.category === k}
            onClick={() => update("category", k)}
            className={cn(
              "shrink-0 rounded-full border px-3 py-1 text-xs font-medium transition-colors duration-150",
              filters.category === k
                ? "border-primary bg-primary text-primary-foreground"
                : "border-border bg-surface text-muted hover:border-primary/40 hover:text-foreground",
            )}
          >
            {v}
          </button>
        ))}
      </div>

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

      <div ref={listTop} className="mb-3 flex min-h-6 scroll-mt-20 flex-wrap items-center gap-2 text-sm">
        {result.data && (
          <span className="text-muted" aria-live="polite">
            {result.data.total} question{result.data.total === 1 ? "" : "s"}
          </span>
        )}
        {filters.topic && (
          <Badge tone="primary" className="gap-1">
            Topic: {filters.topic}
            <button type="button" aria-label="Clear topic" onClick={() => update("topic", "")}>
              <X className="h-3 w-3" aria-hidden />
            </button>
          </Badge>
        )}
        {activeFilters > 0 && (
          <button
            type="button"
            className="text-xs text-muted underline-offset-2 hover:text-foreground hover:underline"
            onClick={() => {
              setFilters(EMPTY_FILTERS);
              setPage(1);
            }}
          >
            Clear all filters
          </button>
        )}
      </div>

      {firstLoad && (
        <ul className="space-y-3" aria-busy="true" aria-label="Loading questions">
          {[0, 1, 2].map((i) => (
            <li key={i}>
              <Card className="space-y-3">
                <div className="flex gap-2"><Skeleton className="h-5 w-28" /><Skeleton className="h-5 w-20" /></div>
                <Skeleton className="h-4 w-11/12" />
                <Skeleton className="h-4 w-2/3" />
                <Skeleton className="h-9 w-full" />
                <Skeleton className="h-9 w-full" />
              </Card>
            </li>
          ))}
        </ul>
      )}
      {!result.loading && <LoadState loading={false} error={result.error} onRetry={result.reload} />}
      {result.data && result.data.items.length === 0 && !result.loading && (
        <EmptyState title="No questions match these filters">Try removing a filter or a different search term.</EmptyState>
      )}
      {result.data && result.data.items.length > 0 && (
        <div className={cn("transition-opacity duration-200", refreshing && "pointer-events-none opacity-50")} aria-busy={refreshing}>
          <ul className="space-y-3">
            {result.data.items.map((q, i) => (
              // key includes the seed: a reshuffle starts every card fresh (option order changed).
              <QuestionCard key={`${shuffle}-${q.id}`} q={q} shuffle={shuffle} index={(page - 1) * pageSize + i + 1} />
            ))}
          </ul>
          <nav className="mt-5 flex items-center justify-between" aria-label="Pagination">
            <Button variant="secondary" size="sm" disabled={page <= 1 || result.loading} onClick={() => goTo(page - 1)}>Previous</Button>
            <span className="text-sm text-muted">Page {page} of {totalPages}</span>
            <Button variant="secondary" size="sm" disabled={page >= totalPages || result.loading} onClick={() => goTo(page + 1)}>Next</Button>
          </nav>
        </div>
      )}
      <PracticeNotice />
    </>
  );
}

type Reveal = { explanation: string | null; correct_option_index: number | null; numeric_answer: number | null };

function QuestionCard({ q, shuffle, index }: { q: Question; shuffle: number; index: number }) {
  const [selected, setSelected] = useState<number | null>(null);
  const [numeric, setNumeric] = useState("");
  const [result, setResult] = useState<{ is_correct: boolean } | null>(null);
  const [reveal, setReveal] = useState<Reveal | null>(null);
  const [hint, setHint] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState<"check" | "hint" | "show" | null>(null);
  const [written, setWritten] = useState(""); // open (interview) questions: the candidate's own answer
  const objective = q.question_type === "mcq" || q.question_type === "numeric";
  const numericValid = numeric.trim() !== "" && Number.isFinite(Number(numeric));

  async function run(kind: "check" | "hint" | "show", fn: () => Promise<void>) {
    setBusy(kind);
    setError(null);
    try {
      await fn();
    } catch (e) {
      setError(errorMessage(e));
    } finally {
      setBusy(null);
    }
  }

  const check = () =>
    run("check", async () => {
      const answer = q.question_type === "mcq" ? { selected_option: selected } : { numeric_response: Number(numeric) };
      setResult(await api(`/questions/${q.id}/check`, { method: "POST", body: { ...answer, shuffle } }));
      setReveal(await api<Reveal>(`/questions/${q.id}/answer`, { query: { shuffle } }));
    });

  // Subjective: key points (there is nothing to check). Objective: a hint only - never the answer.
  const show = () =>
    run("show", async () => {
      setReveal(await api<Reveal>(`/questions/${q.id}/answer`, { query: { shuffle } }));
    });

  const showHint = () =>
    run("hint", async () => {
      setHint((await api<{ hint: string }>(`/questions/${q.id}/hint`)).hint);
    });

  return (
    <li className="fade-in">
      <Card className={cn(
        "hover:border-primary/30",
        result && (result.is_correct ? "border-success/50" : "border-danger/40"),
      )}>
        <div className="mb-3 flex flex-wrap items-center gap-1.5">
          <span className="mr-1 text-xs font-semibold tabular-nums text-muted">Q{index}</span>
          <Badge tone="primary">{label(CATEGORY_LABELS, q.category)}</Badge>
          <Badge>{q.topic}</Badge>
          <Badge tone={DIFFICULTY_TONE[q.difficulty as keyof typeof DIFFICULTY_TONE] ?? "neutral"}>{q.difficulty}</Badge>
          {q.company && <Badge>{q.company.name} practice</Badge>}
          {!result && q.last_result != null && (
            <Badge tone={q.last_result ? "success" : "danger"} className="ml-auto">
              {q.last_result ? "Solved before" : "Got wrong before"}
            </Badge>
          )}
          {!result && q.last_result == null && q.seen && <Badge className="ml-auto">Seen before</Badge>}
        </div>
        <p className="whitespace-pre-wrap font-medium leading-relaxed">{q.question_text}</p>
        {q.question_type === "mcq" && q.options && (
          <fieldset className="mt-4 space-y-2">
            <legend className="sr-only">Options</legend>
            {q.options.map((opt, i) => {
              const isKey = reveal?.correct_option_index === i;
              const wrongPick = result && !result.is_correct && selected === i;
              return (
                <label
                  key={i}
                  className={cn(
                    "flex items-center gap-3 rounded-lg border px-3 py-2.5 text-sm transition-colors duration-150",
                    result ? "cursor-default" : "cursor-pointer hover:border-primary/40 hover:bg-surface-muted",
                    selected === i && !result && "border-primary bg-primary-soft",
                    isKey && "border-success bg-success-soft",
                    wrongPick && "border-danger bg-danger-soft",
                    !isKey && !wrongPick && !(selected === i && !result) && "border-border",
                  )}
                >
                  <input type="radio" className="accent-[var(--primary)]" name={`q-${q.id}`} checked={selected === i}
                    disabled={result !== null} onChange={() => setSelected(i)} />
                  <span className="flex h-5 w-5 shrink-0 items-center justify-center rounded-full border border-current text-[10px] font-semibold text-muted">
                    {String.fromCharCode(65 + i)}
                  </span>
                  <span className="flex-1">{opt}</span>
                  {isKey && <CheckCircle2 className="h-4 w-4 shrink-0 text-success" aria-label="Correct answer" />}
                  {wrongPick && <XCircle className="h-4 w-4 shrink-0 text-danger" aria-label="Your answer" />}
                </label>
              );
            })}
          </fieldset>
        )}
        {q.question_type === "numeric" && (
          <div className="mt-4 max-w-xs">
            <Input aria-label="Your answer" placeholder="Type your answer" inputMode="decimal" value={numeric}
              disabled={result !== null} onChange={(e) => setNumeric(e.target.value)}
              onKeyDown={(e) => { if (e.key === "Enter" && numericValid && !result) check(); }} />
          </div>
        )}
        {!objective && !reveal && (
          <div className="mt-4">
            <label htmlFor={`ans-${q.id}`} className="mb-1.5 block text-sm font-medium">Your answer</label>
            <Textarea id={`ans-${q.id}`} rows={4} maxLength={4000} value={written} onChange={(e) => setWritten(e.target.value)}
              placeholder="Answer as you would in the interview, then compare it with the key points." className="min-h-24" />
            <p className="mt-1 text-xs text-muted">
              {written.trim() ? `${written.trim().split(/\s+/).length} words` : "Tip: a strong answer is usually 80-200 words with one real example."}
            </p>
          </div>
        )}
        <div className="mt-4 flex flex-wrap items-center gap-2">
          {objective && (
            <Button size="sm" onClick={check} loading={busy === "check"}
              disabled={result !== null || (q.question_type === "mcq" ? selected === null : !numericValid)}>
              Check answer
            </Button>
          )}
          {objective ? (
            !result && (
              <Button size="sm" variant="ghost" onClick={showHint} loading={busy === "hint"} disabled={hint !== null}>
                <Lightbulb className="h-4 w-4" aria-hidden /> Hint
              </Button>
            )
          ) : (
            !reveal && (
              <Button size="sm" variant={written.trim() ? "primary" : "secondary"} onClick={show} loading={busy === "show"}>
                {written.trim() ? "Compare with key points" : "Show key points"}
              </Button>
            )
          )}
          {result && (
            <Badge tone={result.is_correct ? "success" : "danger"} className="fade-in">
              {result.is_correct ? "Correct" : "Incorrect"}
            </Badge>
          )}
        </div>
        {error && <Alert tone="danger" className="mt-3">{error}</Alert>}
        {hint && !reveal && (
          <div className="fade-in mt-3 flex gap-2 rounded-lg border border-warning/30 bg-warning-soft p-3 text-sm">
            <Lightbulb className="mt-0.5 h-4 w-4 shrink-0 text-warning" aria-hidden />
            <p><span className="font-medium">Hint: </span>{hint}</p>
          </div>
        )}
        {reveal && !objective && written.trim() !== "" && (
          <div className="fade-in mt-3 grid gap-3 md:grid-cols-2">
            <div className="min-w-0 rounded-lg border border-border p-3 text-sm leading-relaxed">
              <p className="mb-1 text-xs font-semibold uppercase tracking-wide text-muted">Your answer</p>
              <p className="whitespace-pre-wrap break-words">{written}</p>
            </div>
            <div className="min-w-0 rounded-lg bg-surface-muted p-3 text-sm leading-relaxed">
              <p className="mb-1 text-xs font-semibold uppercase tracking-wide text-muted">Key points to cover</p>
              <p className="break-words">{reveal.explanation ?? "No key points available."}</p>
            </div>
          </div>
        )}
        {reveal && (objective || written.trim() === "") && (
          <div className="fade-in mt-3 rounded-lg bg-surface-muted p-3 text-sm leading-relaxed">
            {reveal.numeric_answer != null && <p className="mb-1 font-medium">Answer: {reveal.numeric_answer}</p>}
            <p className="break-words">{reveal.explanation ?? "No explanation available."}</p>
          </div>
        )}
        {reveal && !objective && (
          <div className="mt-3 flex flex-wrap items-center gap-2 text-xs text-muted">
            <span>Want feedback on your answer?</span>
            <LinkButton href="/interviews" size="sm" variant="secondary" className="h-7 text-xs">Practise it in a mock interview</LinkButton>
            {written.trim() !== "" && (
              <button type="button" className="underline-offset-2 hover:text-foreground hover:underline" onClick={() => setReveal(null)}>
                Edit my answer
              </button>
            )}
          </div>
        )}
        <div className="mt-3">
          <Provenance source={q} />
        </div>
        {objective && (
          <div className="mt-2">
            <ReportWrongAnswer endpoint={`/questions/${q.id}/report`} extra={{ shuffle }} />
          </div>
        )}
      </Card>
    </li>
  );
}
