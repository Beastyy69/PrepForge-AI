"use client";

import { Bookmark, CheckCircle2, ChevronDown, CircleDashed, Eye, FilterX, SlidersHorizontal, XCircle } from "lucide-react";
import { useSearchParams } from "next/navigation";
import { useMemo, useState } from "react";
import { Badge, Button, Card, Dialog, EmptyState, PageHeader, Pagination, SearchInput, Select, Skeleton, Tooltip, useToast } from "@/components/ui";
import { CHAPTERS, DIFFICULTIES, QUESTION_TYPES } from "@/lib/mock/catalog";
import { answerLabel, isCorrect, type Question, QUESTIONS } from "@/lib/mock/questions";
import { useStudentStore } from "@/lib/mock/student-store";
import { cn } from "@/lib/utils";

type AttemptStatus = "Unattempted" | "Correct" | "Incorrect";
// Mock attempt history, derived deterministically from the question id.
export function attemptStatus(q: Question): AttemptStatus {
  const n = Number(q.id.slice(2));
  return n % 3 === 0 ? "Unattempted" : n % 5 === 0 ? "Incorrect" : "Correct";
}

const PAGE_SIZE = 8;
const STATUS_OPTIONS = ["All", "Unattempted", "Correct", "Incorrect", "Bookmarked"] as const;

export function QuestionBankPage() {
  const params = useSearchParams();
  const store = useStudentStore();
  const toast = useToast();
  const [search, setSearch] = useState(params.get("q") ?? "");
  const [exam, setExam] = useState("All");
  const [subject, setSubject] = useState("All");
  const [chapter, setChapter] = useState("All");
  const [difficulty, setDifficulty] = useState("All");
  const [type, setType] = useState("All");
  const [status, setStatus] = useState<(typeof STATUS_OPTIONS)[number]>("All");
  const [sort, setSort] = useState<"recent" | "accuracy" | "attempts">("recent");
  const [page, setPage] = useState(1);
  const [open, setOpen] = useState<Question | null>(null);
  const [filtersOpen, setFiltersOpen] = useState(false);

  const published = useMemo(() => QUESTIONS.filter((q) => q.status === "Published" || q.status === "In review"), []);
  const exams = Array.from(new Set(published.map((q) => q.exam)));
  const subjects = Array.from(new Set(published.filter((q) => exam === "All" || q.exam === exam).map((q) => q.subject)));
  const chapters = CHAPTERS.filter((c) => subject === "All" || c.subject === subject).map((c) => c.name);

  const filtered = useMemo(() => {
    const term = search.trim().toLowerCase();
    const out = published.filter((q) => {
      if (term && !`${q.id} ${q.text} ${q.topic} ${q.chapter} ${q.tags.join(" ")}`.toLowerCase().includes(term)) return false;
      if (exam !== "All" && q.exam !== exam) return false;
      if (subject !== "All" && q.subject !== subject) return false;
      if (chapter !== "All" && q.chapter !== chapter) return false;
      if (difficulty !== "All" && q.difficulty !== difficulty) return false;
      if (type !== "All" && q.type !== type) return false;
      if (status === "Bookmarked") return store.bookmarks.some((b) => b.id === q.id);
      if (status !== "All" && attemptStatus(q) !== status) return false;
      return true;
    });
    return out.sort((a, b) => (sort === "accuracy" ? a.accuracy - b.accuracy : sort === "attempts" ? b.attempts - a.attempts : b.updatedAt.localeCompare(a.updatedAt)));
  }, [published, search, exam, subject, chapter, difficulty, type, status, sort, store.bookmarks]);

  const pageCount = Math.max(1, Math.ceil(filtered.length / PAGE_SIZE));
  const current = Math.min(page, pageCount);
  const rows = filtered.slice((current - 1) * PAGE_SIZE, current * PAGE_SIZE);
  const active = [exam, subject, chapter, difficulty, type, status].filter((v) => v !== "All").length + (search ? 1 : 0);

  function reset() {
    setSearch("");
    setExam("All");
    setSubject("All");
    setChapter("All");
    setDifficulty("All");
    setType("All");
    setStatus("All");
    setPage(1);
  }

  const set = <T,>(fn: (v: T) => void) => (v: T) => {
    fn(v);
    setPage(1);
  };

  const filterFields = (
    <>
      <FilterSelect label="Exam" value={exam} onChange={set((v: string) => { setExam(v); setSubject("All"); setChapter("All"); })} options={["All", ...exams]} />
      <FilterSelect label="Subject" value={subject} onChange={set((v: string) => { setSubject(v); setChapter("All"); })} options={["All", ...subjects]} />
      <FilterSelect label="Chapter" value={chapter} onChange={set(setChapter)} options={["All", ...chapters]} />
      <FilterSelect label="Difficulty" value={difficulty} onChange={set(setDifficulty)} options={["All", ...DIFFICULTIES]} />
      <FilterSelect label="Type" value={type} onChange={set(setType)} options={["All", ...QUESTION_TYPES]} />
      <FilterSelect label="Status" value={status} onChange={set((v: string) => setStatus(v as (typeof STATUS_OPTIONS)[number]))} options={[...STATUS_OPTIONS]} />
    </>
  );

  return (
    <>
      <PageHeader eyebrow="Question bank" title="Practise any question, any chapter" description={`${published.length} questions in this demo bank · original and exam-pattern based, reviewed by faculty.`} />

      <Card className="mb-4 p-4">
        <div className="flex flex-col gap-3 md:flex-row md:items-center">
          <SearchInput
            value={search}
            onChange={(v) => {
              setSearch(v);
              setPage(1);
            }}
            placeholder="Search by keyword, topic, tag or ID (e.g. Q-01082)"
            className="flex-1"
          />
          <div className="flex gap-2">
            <Select value={sort} onChange={(e) => setSort(e.target.value as typeof sort)} aria-label="Sort questions" className="w-auto">
              <option value="recent">Recently added</option>
              <option value="accuracy">Lowest accuracy first</option>
              <option value="attempts">Most attempted</option>
            </Select>
            <Button variant="secondary" className="lg:hidden" onClick={() => setFiltersOpen((o) => !o)} aria-expanded={filtersOpen}>
              <SlidersHorizontal className="h-4 w-4" /> Filters {active > 0 && <Badge tone="primary">{active}</Badge>}
            </Button>
          </div>
        </div>
        <div className={cn("mt-3 grid-cols-2 gap-3 sm:grid-cols-3 lg:grid lg:grid-cols-6", filtersOpen ? "grid" : "hidden")}>{filterFields}</div>
        {active > 0 && (
          <div className="mt-3 flex items-center justify-between border-t border-border pt-3 text-sm">
            <p className="text-muted">
              <strong className="text-foreground tnum">{filtered.length}</strong> matching questions
            </p>
            <Button variant="ghost" size="sm" onClick={reset}>
              <FilterX className="h-4 w-4" /> Clear filters
            </Button>
          </div>
        )}
      </Card>

      {filtered.length === 0 ? (
        <EmptyState icon={FilterX} title="No questions match these filters" action={<Button variant="secondary" onClick={reset}>Clear all filters</Button>}>
          Try a broader chapter or remove the status filter.
        </EmptyState>
      ) : (
        <ul className="space-y-3">
          {rows.map((q) => {
            const st = attemptStatus(q);
            const saved = store.bookmarks.some((b) => b.id === q.id);
            return (
              <li key={q.id}>
                <Card className="p-4 transition-colors hover:border-border-strong sm:p-5">
                  <div className="flex items-start gap-3">
                    <div className="min-w-0 flex-1">
                      <div className="flex flex-wrap items-center gap-1.5">
                        <span className="font-mono text-[11px] text-muted">{q.id}</span>
                        <Badge tone={q.difficulty === "Hard" ? "danger" : q.difficulty === "Medium" ? "warning" : "success"}>{q.difficulty}</Badge>
                        <Badge tone="outline">{q.type}</Badge>
                        <Badge>{q.exam}</Badge>
                        {st === "Correct" && (
                          <span className="flex items-center gap-1 text-xs text-success">
                            <CheckCircle2 className="h-3.5 w-3.5" /> Solved
                          </span>
                        )}
                        {st === "Incorrect" && (
                          <span className="flex items-center gap-1 text-xs text-danger">
                            <XCircle className="h-3.5 w-3.5" /> Got wrong
                          </span>
                        )}
                        {st === "Unattempted" && (
                          <span className="flex items-center gap-1 text-xs text-muted">
                            <CircleDashed className="h-3.5 w-3.5" /> New
                          </span>
                        )}
                      </div>
                      <p className="mt-2 text-[15px] leading-relaxed">{q.text}</p>
                      <p className="mt-2 text-xs text-muted">
                        {q.subject} › {q.chapter} › {q.topic} · {q.attempts.toLocaleString("en-IN")} attempts · {q.accuracy}% got it right
                      </p>
                    </div>
                    <Tooltip content={saved ? "Remove bookmark" : "Bookmark"}>
                      <button
                        type="button"
                        aria-pressed={saved}
                        aria-label={saved ? `Remove bookmark ${q.id}` : `Bookmark ${q.id}`}
                        onClick={() => {
                          const added = store.toggleBookmark(q.id);
                          toast({ title: added ? "Saved to bookmarks" : "Removed from bookmarks", description: q.id });
                        }}
                        className={cn("grid h-9 w-9 shrink-0 place-items-center rounded-lg border border-border hover:bg-surface-muted", saved && "border-primary/40 bg-primary-soft text-primary")}
                      >
                        <Bookmark className={cn("h-4 w-4", saved && "fill-current")} />
                      </button>
                    </Tooltip>
                  </div>
                  <div className="mt-3 flex justify-end">
                    <Button size="sm" variant="secondary" onClick={() => setOpen(q)}>
                      <Eye className="h-3.5 w-3.5" /> Attempt
                    </Button>
                  </div>
                </Card>
              </li>
            );
          })}
        </ul>
      )}
      {filtered.length > 0 && (
        <div className="mt-5">
          <Pagination page={current} pageCount={pageCount} onChange={setPage} total={filtered.length} pageSize={PAGE_SIZE} />
        </div>
      )}
      <QuestionDialog q={open} onClose={() => setOpen(null)} />
    </>
  );
}

function FilterSelect({ label, value, onChange, options }: { label: string; value: string; onChange: (v: string) => void; options: readonly string[] }) {
  const id = `f-${label.toLowerCase()}`;
  return (
    <div>
      <label htmlFor={id} className="mb-1 block text-xs font-medium text-muted">
        {label}
      </label>
      <div className="relative">
        <select
          id={id}
          value={value}
          onChange={(e) => onChange(e.target.value)}
          className={cn(
            "h-9 w-full appearance-none rounded-lg border bg-surface pl-3 pr-8 text-sm focus:border-primary focus:outline-none focus:ring-2 focus:ring-primary/20",
            value !== "All" ? "border-primary/50 text-foreground" : "border-border text-muted",
          )}
        >
          {options.map((o) => (
            <option key={o}>{o}</option>
          ))}
        </select>
        <ChevronDown className="pointer-events-none absolute right-2.5 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-muted" />
      </div>
    </div>
  );
}

/** Single-question attempt dialog, also reused by bookmarks. */
export function QuestionDialog({ q, onClose }: { q: Question | null; onClose: () => void }) {
  const [sel, setSel] = useState<number[]>([]);
  const [num, setNum] = useState("");
  const [text, setText] = useState("");
  const [checked, setChecked] = useState(false);
  const [loading, setLoading] = useState(false);

  function close() {
    onClose();
    setSel([]);
    setNum("");
    setText("");
    setChecked(false);
  }

  function check() {
    setLoading(true);
    window.setTimeout(() => {
      setLoading(false);
      setChecked(true);
    }, 450);
  }

  const response = q?.type === "MCQ" ? sel[0] : q?.type === "Multi-select" ? sel : num;
  const ok = q && checked ? isCorrect(q, response) : null;

  return (
    <Dialog
      open={!!q}
      onClose={close}
      size="lg"
      title={q ? `${q.id} · ${q.chapter}` : ""}
      description={q ? `${q.subject} · ${q.difficulty} · +${q.marks} / −${q.negative}` : undefined}
      footer={
        checked ? (
          <Button onClick={close}>Done</Button>
        ) : (
          <>
            <Button variant="secondary" onClick={() => setChecked(true)}>
              Show solution
            </Button>
            <Button onClick={check} loading={loading} disabled={q?.type === "Descriptive" ? text.trim().length < 10 : response === undefined || response === "" || (Array.isArray(response) && !response.length)}>
              Check answer
            </Button>
          </>
        )
      }
    >
      {q && (
        <div className="space-y-4">
          <p className="text-[15px] leading-relaxed">{q.text}</p>
          {q.options && (
            <div className="space-y-2">
              {q.options.map((o, i) => {
                const on = sel.includes(i);
                const right = checked && (Array.isArray(q.answer) ? q.answer.includes(i) : q.answer === i);
                const wrong = checked && on && !right;
                return (
                  <button
                    key={i}
                    type="button"
                    disabled={checked}
                    role={q.type === "MCQ" ? "radio" : "checkbox"}
                    aria-checked={on}
                    onClick={() => setSel(q.type === "MCQ" ? [i] : on ? sel.filter((x) => x !== i) : [...sel, i])}
                    className={cn(
                      "flex w-full items-center gap-3 rounded-xl border px-3 py-2.5 text-left text-sm",
                      right ? "border-success bg-success-soft" : wrong ? "border-danger bg-danger-soft" : on ? "border-primary bg-primary-soft" : "border-border hover:bg-surface-muted/60",
                    )}
                  >
                    <span className="grid h-6 w-6 shrink-0 place-items-center rounded-full bg-surface-muted text-xs font-semibold">{String.fromCharCode(65 + i)}</span>
                    <span className="flex-1">{o}</span>
                    {right && <CheckCircle2 className="h-4 w-4 text-success" />}
                    {wrong && <XCircle className="h-4 w-4 text-danger" />}
                  </button>
                );
              })}
            </div>
          )}
          {q.type === "Numeric" && (
            <input
              aria-label="Numeric answer"
              inputMode="decimal"
              disabled={checked}
              value={num}
              onChange={(e) => setNum(e.target.value.replace(/[^0-9.\-]/g, ""))}
              placeholder="Enter a number"
              className="h-10 w-48 rounded-lg border border-border bg-surface px-3 text-sm focus:border-primary focus:outline-none focus:ring-2 focus:ring-primary/20"
            />
          )}
          {q.type === "Descriptive" && (
            <textarea
              aria-label="Your answer"
              disabled={checked}
              value={text}
              onChange={(e) => setText(e.target.value)}
              rows={5}
              placeholder="Write your answer. The model answer appears after you check."
              className="w-full rounded-lg border border-border bg-surface p-3 text-sm focus:border-primary focus:outline-none focus:ring-2 focus:ring-primary/20"
            />
          )}
          {loading && <Skeleton className="h-20" />}
          {checked && (
            <div className={cn("fade-in rounded-xl border p-4 text-sm", ok === true ? "border-success/30 bg-success-soft" : ok === false ? "border-danger/30 bg-danger-soft" : "border-border bg-surface-muted/50")}>
              <p className="font-semibold">{ok === true ? "Correct — nicely done." : ok === false ? `Not quite. Answer: ${answerLabel(q)}` : q.type === "Descriptive" ? "Model answer" : `Answer: ${answerLabel(q)}`}</p>
              {q.type === "Descriptive" && <p className="mt-1">{String(q.answer)}</p>}
              <p className="mt-2 leading-relaxed text-foreground/80">{q.explanation}</p>
            </div>
          )}
        </div>
      )}
    </Dialog>
  );
}
