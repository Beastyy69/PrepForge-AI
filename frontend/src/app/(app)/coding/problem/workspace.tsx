"use client";

import Link from "next/link";
import { Fragment, useCallback, useEffect, useMemo, useState } from "react";
import {
  ArrowLeft,
  BadgeCheck,
  Bot,
  ChevronDown,
  CircleCheck,
  CircleX,
  ExternalLink,
  Lightbulb,
  Play,
  Plus,
  RotateCcw,
  Send,
  X,
} from "lucide-react";
import { CodeEditor } from "@/components/coding/code-editor";
import { Alert, Badge, Button, LoadState, Select } from "@/components/ui";
import { api, errorMessage } from "@/lib/api";
import { useApi } from "@/lib/use-api";
import { cn, formatDate } from "@/lib/utils";

type Example = { input: string; output: string; explanation: string };
type Problem = {
  slug: string;
  title: string;
  statement: string;
  input_format: string;
  output_format: string;
  constraints: string;
  difficulty: "easy" | "medium" | "hard";
  topic: string;
  tags: string[];
  origin: "authentic" | "ai_generated";
  source_name: string | null;
  source_url: string | null;
  hints: string[];
  company: { slug: string; name: string } | null;
  starter_code: Record<string, string>;
  examples: Example[];
  sample_tests: { input: string; expected_output: string }[];
  hidden_test_count: number;
  time_limit_seconds: number;
};
type CaseResult = {
  case: number;
  hidden: boolean;
  status: string;
  input?: string;
  expected_output?: string;
  stdout?: string;
  stderr?: string;
  compile_output?: string;
  time?: string | null;
};
type RunResult = {
  kind: "run" | "submit";
  status: string;
  passed: number;
  total: number;
  results: CaseResult[];
  invalid?: { case: number; message: string }[];
  max_time?: number | null;
};
type Feedback = { hint: string; complexity: { estimate: string; method: string }; generated_by: string; disclaimer: string };
type Submission = { id: number; kind: string; language: string; status: string; passed: number; total: number; created_at: string };

const LANGUAGES = [
  { id: "python", name: "Python 3" },
  { id: "cpp", name: "C++" },
  { id: "java", name: "Java" },
  { id: "c", name: "C" },
];
const DIFF_TEXT = { easy: "text-success", medium: "text-warning", hard: "text-danger" } as const;
const VERDICT: Record<string, string> = {
  accepted: "Accepted",
  wrong_answer: "Wrong Answer",
  time_limit_exceeded: "Time Limit Exceeded",
  memory_limit_exceeded: "Memory Limit Exceeded",
  runtime_error: "Runtime Error",
  compilation_error: "Compilation Error",
  invalid_input: "Invalid Testcase",
};
const verdict = (s: string) => VERDICT[s] ?? s.replace(/_/g, " ").replace(/\b\w/g, (c) => c.toUpperCase());
const MAX_CASES = 8;

/** Tiny formatter for statements: paragraphs, "- " bullet lists and `inline code`. */
function RichText({ text, className }: { text: string; className?: string }) {
  const blocks = text.split(/\n{2,}/);
  const inline = (line: string) =>
    line.split(/(`[^`]+`)/g).map((part, i) =>
      part.startsWith("`") && part.endsWith("`") && part.length > 2 ? (
        <code key={i} className="rounded bg-surface-muted px-1 py-0.5 font-mono text-[0.85em]">{part.slice(1, -1)}</code>
      ) : (
        <Fragment key={i}>{part}</Fragment>
      ),
    );
  return (
    <div className={cn("space-y-3 text-sm leading-relaxed", className)}>
      {blocks.map((block, b) => {
        const lines = block.split("\n");
        const isList = lines.every((l) => /^(- |\d+\. )/.test(l));
        if (isList) {
          const ordered = /^\d+\. /.test(lines[0]);
          const Tag = ordered ? "ol" : "ul";
          return (
            <Tag key={b} className={cn("space-y-1 pl-5", ordered ? "list-decimal" : "list-disc")}>
              {lines.map((l, i) => <li key={i}>{inline(l.replace(/^(- |\d+\. )/, ""))}</li>)}
            </Tag>
          );
        }
        return (
          <p key={b}>
            {lines.map((l, i) => (
              <Fragment key={i}>
                {i > 0 && <br />}
                {inline(l)}
              </Fragment>
            ))}
          </p>
        );
      })}
    </div>
  );
}

function Tabs<T extends string>({ value, onChange, items, label }: { value: T; onChange: (v: T) => void; items: { id: T; name: React.ReactNode }[]; label: string }) {
  return (
    <div role="tablist" aria-label={label} className="flex gap-1 overflow-x-auto">
      {items.map((t) => (
        <button
          key={t.id}
          role="tab"
          type="button"
          aria-selected={value === t.id}
          onClick={() => onChange(t.id)}
          className={cn(
            "-mb-px shrink-0 border-b-2 px-3 py-2 text-sm",
            value === t.id ? "border-primary font-medium text-foreground" : "border-transparent text-muted hover:text-foreground",
          )}
        >
          {t.name}
        </button>
      ))}
    </div>
  );
}

function Block({ title, children, tone }: { title: string; children: React.ReactNode; tone?: "danger" | "success" }) {
  return (
    <div>
      <p className="mb-1 text-xs font-medium text-muted">{title}</p>
      <pre
        className={cn(
          "max-h-52 overflow-auto rounded-md bg-surface-muted px-3 py-2 font-mono text-[13px] whitespace-pre-wrap",
          tone === "danger" && "text-danger",
          tone === "success" && "text-success",
        )}
      >
        {children}
      </pre>
    </div>
  );
}

function SourceBadge({ p }: { p: Problem }) {
  if (p.origin === "authentic")
    return (
      <a
        href={p.source_url ?? undefined}
        target="_blank"
        rel="noreferrer"
        className="inline-flex items-center gap-1 rounded-full bg-primary-soft px-2 py-0.5 text-xs font-medium text-primary hover:underline"
        title="Classic problem. The statement is written in our own words; open the original for discussion and editorials."
      >
        <BadgeCheck aria-hidden className="size-3.5" /> {p.source_name} <ExternalLink aria-hidden className="size-3" />
      </a>
    );
  return (
    <Badge tone="warning" className="gap-1" title="An original problem written by AI. Its tests are computed and cross-checked by reference solutions.">
      <Bot aria-hidden className="size-3.5" /> AI-generated · verified
    </Badge>
  );
}

export function CodingWorkspace({ slug }: { slug: string }) {
  const problem = useApi(() => api<Problem>(`/coding/problems/${slug}`), [slug]);
  const status = useApi(() => api<{ execution_available: boolean }>("/coding/status"));
  const history = useApi(() => api<Submission[]>(`/coding/problems/${slug}/submissions`), [slug]);
  const [language, setLanguage] = useState("python");
  const [code, setCode] = useState<Record<string, string>>({});
  const [plain, setPlain] = useState(false);
  const [leftTab, setLeftTab] = useState<"description" | "hints" | "submissions">("description");
  const [consoleTab, setConsoleTab] = useState<"testcase" | "result">("testcase");
  const [cases, setCases] = useState<string[] | null>(null);
  const [caseIndex, setCaseIndex] = useState(0);
  const [resultIndex, setResultIndex] = useState(0);
  const [shownHints, setShownHints] = useState(0);
  const [result, setResult] = useState<RunResult | null>(null);
  const [feedback, setFeedback] = useState<Feedback | null>(null);
  const [busy, setBusy] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const draftKey = `pf-code-${slug}-${language}`;
  const p = problem.data;
  const source = code[language] ?? "";
  const canRun = !!status.data?.execution_available;
  const testcases = useMemo(() => cases ?? p?.sample_tests.map((t) => t.input) ?? [], [cases, p]);

  // Restore local draft or starter code (drafts stay in this browser only).
  useEffect(() => {
    if (!p) return;
    let saved: string | null = null;
    try {
      saved = localStorage.getItem(draftKey);
    } catch {}
    // eslint-disable-next-line react-hooks/set-state-in-effect -- initialise editor content
    setCode((c) => (c[language] !== undefined ? c : { ...c, [language]: saved ?? p.starter_code[language] ?? "" }));
  }, [p, language, draftKey]);

  function edit(v: string) {
    setCode((c) => ({ ...c, [language]: v }));
    try {
      localStorage.setItem(draftKey, v);
    } catch {}
  }

  function setCase(i: number, v: string) {
    setCases(testcases.map((c, j) => (j === i ? v : c)));
  }
  function addCase(text?: string) {
    if (testcases.length >= MAX_CASES) return;
    setCases([...testcases, text ?? testcases[caseIndex] ?? ""]);
    setCaseIndex(testcases.length);
    setConsoleTab("testcase");
  }
  function removeCase(i: number) {
    if (testcases.length <= 1) return;
    setCases(testcases.filter((_, j) => j !== i));
    setCaseIndex((k) => Math.max(0, k >= i ? k - 1 : k));
  }

  const run = useCallback(
    async (kind: "run" | "submit" | "feedback") => {
      if (kind !== "feedback" && !canRun) return;
      setBusy(kind);
      setError(null);
      try {
        if (kind === "feedback") {
          setFeedback(await api<Feedback>(`/coding/problems/${slug}/feedback`, { method: "POST", body: { language, source_code: source } }));
          setLeftTab("hints");
          return;
        }
        // Run: the cases in the Testcase tab (expected output comes from the reference solution). Submit: all tests.
        const body = { language, source_code: source, custom_inputs: kind === "run" ? testcases : undefined };
        setConsoleTab("result");
        const r = await api<Omit<RunResult, "kind">>(`/coding/problems/${slug}/${kind}`, { method: "POST", body });
        setResult({ ...r, kind });
        const firstFail = r.results.findIndex((c) => c.status !== "passed");
        setResultIndex(firstFail >= 0 ? firstFail : 0);
        if (kind === "submit") setLeftTab("submissions");
        history.reload();
      } catch (e) {
        setError(errorMessage(e));
      } finally {
        setBusy(null);
      }
    },
    [canRun, history, language, slug, source, testcases],
  );

  // Ctrl+Enter runs, Ctrl+Shift+Enter submits (like LeetCode).
  useEffect(() => {
    function onKey(e: KeyboardEvent) {
      if ((e.ctrlKey || e.metaKey) && e.key === "Enter" && !busy) {
        e.preventDefault();
        void run(e.shiftKey ? "submit" : "run");
      }
    }
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [busy, run]);

  if (!p) return <LoadState loading={problem.loading} error={problem.error} onRetry={problem.reload} />;

  const accepted = result?.status === "accepted";
  const shown = result?.results[resultIndex];
  const failedSubmit = result?.kind === "submit" && !accepted ? result.results[result.results.length - 1] : undefined;
  const compileError = result?.results.find((c) => c.compile_output)?.compile_output;

  return (
    <div className="flex flex-col gap-3 xl:h-[calc(100vh-4rem)]">
      {/* Top bar */}
      <div className="flex flex-wrap items-center gap-2">
        <Link href="/coding" className="inline-flex items-center gap-1 text-sm text-muted hover:text-foreground">
          <ArrowLeft aria-hidden className="size-4" /> Problem list
        </Link>
        <div className="ml-auto flex flex-wrap items-center gap-2">
          <Button variant="secondary" disabled={!canRun} loading={busy === "run"} onClick={() => run("run")} title="Run the testcases (Ctrl+Enter)">
            <Play aria-hidden className="size-4" /> Run
          </Button>
          <Button
            disabled={!canRun}
            loading={busy === "submit"}
            onClick={() => run("submit")}
            title="Submit against all tests (Ctrl+Shift+Enter)"
            className="bg-success text-white hover:bg-success hover:opacity-90"
          >
            <Send aria-hidden className="size-4" /> Submit
          </Button>
        </div>
      </div>
      {!canRun && status.data && (
        <Alert tone="warning" title="Execution unavailable">No code runner is configured, so Run and Submit are disabled. Nothing is executed on the API server.</Alert>
      )}
      {error && <Alert tone="danger">{error}</Alert>}

      <div className="grid min-h-0 flex-1 gap-3 xl:grid-cols-[minmax(0,1fr)_minmax(0,1.2fr)]">
        {/* Left: description / hints / submissions */}
        <section className="flex min-h-0 flex-col rounded-xl border border-border bg-surface">
          <div className="border-b border-border px-3">
            <Tabs
              label="Problem"
              value={leftTab}
              onChange={setLeftTab}
              items={[
                { id: "description", name: "Description" },
                { id: "hints", name: `Hints (${p.hints.length})` },
                { id: "submissions", name: "Submissions" },
              ]}
            />
          </div>
          <div className="min-h-0 flex-1 overflow-y-auto p-5">
            {leftTab === "description" && (
              <article>
                <h1 className="text-xl font-semibold">{p.title}</h1>
                <div className="mt-2 flex flex-wrap items-center gap-1.5 text-sm">
                  <span className={cn("rounded-full bg-surface-muted px-2 py-0.5 text-xs font-medium capitalize", DIFF_TEXT[p.difficulty])}>{p.difficulty}</span>
                  <Badge>{p.topic}</Badge>
                  <SourceBadge p={p} />
                  {p.company && <Badge tone="primary">Asked style: {p.company.name}</Badge>}
                </div>

                <RichText text={p.statement} className="mt-4" />

                <h2 className="mt-5 text-sm font-semibold">Input format</h2>
                <RichText text={p.input_format} className="mt-1 text-muted" />
                <h2 className="mt-3 text-sm font-semibold">Output format</h2>
                <RichText text={p.output_format} className="mt-1 text-muted" />

                {p.examples.map((ex, i) => (
                  <div key={i} className="mt-5">
                    <p className="text-sm font-semibold">Example {i + 1}</p>
                    <div className="mt-2 space-y-2 border-l-2 border-border pl-3">
                      <Block title="Input">{ex.input}</Block>
                      <Block title="Output">{ex.output}</Block>
                      {ex.explanation && (
                        <p className="text-sm">
                          <span className="font-medium">Explanation: </span>
                          <span className="text-muted">{ex.explanation}</span>
                        </p>
                      )}
                    </div>
                  </div>
                ))}

                <h2 className="mt-5 text-sm font-semibold">Constraints</h2>
                <ul className="mt-1 list-disc space-y-0.5 pl-5 text-sm">
                  {p.constraints.split("\n").map((c) => (
                    <li key={c}><code className="font-mono text-[13px]">{c}</code></li>
                  ))}
                  <li>Time limit: {p.time_limit_seconds}s per test</li>
                </ul>

                {p.tags.length > 0 && (
                  <div className="mt-5 flex flex-wrap gap-1.5">
                    {p.tags.map((t) => <Badge key={t}>{t}</Badge>)}
                  </div>
                )}
                <p className="mt-5 border-t border-border pt-3 text-xs text-muted">
                  Submit runs {p.sample_tests.length + p.hidden_test_count} tests ({p.hidden_test_count} hidden, including edge cases and
                  large inputs) and stops at the first failing one. Every expected output is computed by a reference solution and
                  cross-checked against a brute-force solution. Output is compared exactly, ignoring only trailing spaces.
                  {p.origin === "authentic"
                    ? " This is a well-known classic; the statement is written in our own words."
                    : " This is an original practice problem written by AI, not a real past question."}
                </p>
              </article>
            )}

            {leftTab === "hints" && (
              <div className="space-y-3 text-sm">
                {p.hints.slice(0, shownHints).map((h, i) => (
                  <div key={i} className="rounded-lg border border-border p-3">
                    <p className="mb-1 text-xs font-medium text-muted">Hint {i + 1}</p>
                    <RichText text={h} />
                  </div>
                ))}
                {shownHints < p.hints.length && (
                  <Button variant="secondary" size="sm" onClick={() => setShownHints((n) => n + 1)}>
                    <ChevronDown aria-hidden className="size-4" /> Show hint {shownHints + 1} of {p.hints.length}
                  </Button>
                )}
                <div className="border-t border-border pt-3">
                  <p className="text-muted">Stuck on your own code? Get a nudge and a rough complexity estimate. It never writes the solution.</p>
                  <Button className="mt-2" variant="secondary" size="sm" loading={busy === "feedback"} onClick={() => run("feedback")}>
                    <Lightbulb aria-hidden className="size-4" /> Review my code
                  </Button>
                  {feedback && (
                    <div className="mt-3 space-y-2">
                      <RichText text={feedback.hint} />
                      <p>
                        Complexity estimate: <strong>{feedback.complexity.estimate}</strong>{" "}
                        <span className="text-muted">({feedback.complexity.method})</span>
                      </p>
                      <p className="text-xs text-muted">Source: {feedback.generated_by}. {feedback.disclaimer}</p>
                    </div>
                  )}
                </div>
              </div>
            )}

            {leftTab === "submissions" && (
              <table className="w-full text-sm">
                <thead className="text-left text-xs text-muted">
                  <tr>
                    <th scope="col" className="py-1 font-medium">Result</th>
                    <th scope="col" className="py-1 font-medium">Language</th>
                    <th scope="col" className="py-1 font-medium">Tests</th>
                    <th scope="col" className="py-1 text-right font-medium">When</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-border">
                  {history.data?.filter((s) => s.kind === "submit").length === 0 && (
                    <tr><td colSpan={4} className="py-3 text-muted">No submissions yet. Run your code on the testcases, then submit.</td></tr>
                  )}
                  {history.data?.filter((s) => s.kind === "submit").map((s) => (
                    <tr key={s.id}>
                      <td className={cn("py-2 font-medium", s.status === "accepted" ? "text-success" : "text-danger")}>{verdict(s.status)}</td>
                      <td className="py-2 text-muted">{LANGUAGES.find((l) => l.id === s.language)?.name ?? s.language}</td>
                      <td className="py-2 text-muted">{s.passed}/{s.total}</td>
                      <td className="py-2 text-right text-xs text-muted">{formatDate(s.created_at)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            )}
          </div>
        </section>

        {/* Right: editor + console */}
        <div className="flex min-h-0 flex-col gap-3">
          <section className="flex min-h-0 flex-col overflow-hidden rounded-xl border border-border bg-surface xl:flex-[3]">
            <div className="flex flex-wrap items-center gap-2 border-b border-border px-3 py-1.5">
              <Select aria-label="Language" className="h-8 w-32 py-0 text-sm" value={language} onChange={(e) => setLanguage(e.target.value)}>
                {LANGUAGES.map((l) => <option key={l.id} value={l.id}>{l.name}</option>)}
              </Select>
              <label className="ml-auto flex items-center gap-1.5 text-xs text-muted" title="A plain textarea for screen readers and slow devices">
                <input type="checkbox" checked={plain} onChange={(e) => setPlain(e.target.checked)} /> Plain editor
              </label>
              <Button variant="ghost" size="sm" onClick={() => edit(p.starter_code[language] ?? "")} title="Reset to starter code">
                <RotateCcw aria-hidden className="size-4" /> Reset
              </Button>
            </div>
            <div className="h-[420px] xl:h-auto xl:min-h-0 xl:flex-1">
              <CodeEditor language={language} value={source} onChange={edit} plain={plain} height="100%" bare />
            </div>
          </section>

          <section className="flex min-h-[260px] flex-col rounded-xl border border-border bg-surface xl:flex-[2]" aria-live="polite">
            <div className="border-b border-border px-3">
              <Tabs
                label="Console"
                value={consoleTab}
                onChange={setConsoleTab}
                items={[
                  { id: "testcase", name: "Testcase" },
                  {
                    id: "result",
                    name: (
                      <span className="inline-flex items-center gap-1.5">
                        Test result
                        {result && <span className={cn("size-2 rounded-full", accepted ? "bg-success" : "bg-danger")} />}
                      </span>
                    ),
                  },
                ]}
              />
            </div>
            <div className="min-h-0 flex-1 overflow-y-auto p-3">
              {consoleTab === "testcase" && (
                <>
                  <div className="mb-2 flex flex-wrap items-center gap-1.5">
                    {testcases.map((_, i) => (
                      <span key={i} className={cn("group inline-flex items-center rounded-md text-sm", caseIndex === i ? "bg-surface-muted font-medium" : "text-muted")}>
                        <button type="button" className="px-3 py-1" onClick={() => setCaseIndex(i)}>Case {i + 1}</button>
                        {testcases.length > 1 && (
                          <button type="button" aria-label={`Remove case ${i + 1}`} className="pr-2 opacity-60 hover:opacity-100" onClick={() => removeCase(i)}>
                            <X aria-hidden className="size-3.5" />
                          </button>
                        )}
                      </span>
                    ))}
                    {testcases.length < MAX_CASES && (
                      <button type="button" aria-label="Add a testcase" title="Add a testcase (copies the current one)" className="rounded-md p-1 text-muted hover:bg-surface-muted hover:text-foreground" onClick={() => addCase()}>
                        <Plus aria-hidden className="size-4" />
                      </button>
                    )}
                    {cases && (
                      <button type="button" className="ml-auto text-xs text-muted hover:text-foreground" onClick={() => { setCases(null); setCaseIndex(0); }}>
                        Reset testcases
                      </button>
                    )}
                  </div>
                  <label className="mb-1 block text-xs font-medium text-muted" htmlFor="case-input">Input (exactly as your program reads it from standard input)</label>
                  <textarea
                    id="case-input"
                    spellCheck={false}
                    value={testcases[caseIndex] ?? ""}
                    onChange={(e) => setCase(caseIndex, e.target.value)}
                    className="min-h-28 w-full resize-y rounded-md border border-border bg-surface-muted px-3 py-2 font-mono text-[13px] focus:border-primary focus:outline-none"
                  />
                  <p className="mt-1 text-xs text-muted">Edit or add cases freely. The expected output is computed by the reference solution, and the input is checked against the constraints.</p>
                </>
              )}

              {consoleTab === "result" && !result && !busy && <p className="text-sm text-muted">Run or submit your code to see results here.</p>}
              {consoleTab === "result" && busy && (busy === "run" || busy === "submit") && (
                <p role="status" className="text-sm text-muted">
                  {busy === "submit" ? "Judging against all tests…" : "Running your testcases…"} usually 5–15 seconds.
                </p>
              )}
              {consoleTab === "result" && result && !busy && (
                <div className="space-y-3">
                  <div className="flex flex-wrap items-baseline gap-x-3 gap-y-1">
                    <p className={cn("text-xl font-semibold", accepted ? "text-success" : "text-danger")}>{verdict(result.status)}</p>
                    {result.status !== "invalid_input" && (
                      <p className="text-sm text-muted">
                        {result.passed}/{result.total} testcases passed
                        {result.kind === "submit" && accepted && result.max_time != null && ` · slowest test ${result.max_time}s`}
                      </p>
                    )}
                  </div>

                  {result.invalid?.map((inv) => (
                    <Alert key={inv.case} tone="danger" title={`Case ${inv.case} does not follow the input format`}>{inv.message}</Alert>
                  ))}
                  {compileError && <Block title="Compile error" tone="danger">{compileError}</Block>}

                  {/* Run: per-case tabs like LeetCode */}
                  {result.kind === "run" && result.results.length > 0 && !compileError && (
                    <>
                      <div className="flex flex-wrap gap-1.5">
                        {result.results.map((c, i) => (
                          <button
                            key={c.case}
                            type="button"
                            onClick={() => setResultIndex(i)}
                            className={cn("inline-flex items-center gap-1.5 rounded-md px-3 py-1 text-sm", resultIndex === i ? "bg-surface-muted font-medium" : "text-muted")}
                          >
                            {c.status === "passed" ? <CircleCheck aria-label="passed" className="size-3.5 text-success" /> : <CircleX aria-label="failed" className="size-3.5 text-danger" />}
                            Case {c.case}
                          </button>
                        ))}
                      </div>
                      {shown && (
                        <div className="space-y-2">
                          {shown.status !== "passed" && shown.status !== "wrong_answer" && <p className="text-sm font-medium text-danger">{verdict(shown.status)}</p>}
                          {shown.stderr && <Block title="Error" tone="danger">{shown.stderr}</Block>}
                          <Block title="Input">{shown.input}</Block>
                          <div className="grid gap-2 sm:grid-cols-2">
                            <Block title="Your output" tone={shown.status === "passed" ? undefined : "danger"}>{shown.stdout || " "}</Block>
                            <Block title="Expected">{shown.expected_output}</Block>
                          </div>
                        </div>
                      )}
                    </>
                  )}

                  {/* Submit: the failing test (hidden ones are shown when small, like LeetCode) */}
                  {failedSubmit && !compileError && (
                    <div className="space-y-2">
                      <p className="text-sm">
                        Failed on test {failedSubmit.case}
                        {failedSubmit.hidden ? " (hidden)" : ""}: <span className="font-medium text-danger">{verdict(failedSubmit.status)}</span>
                      </p>
                      {failedSubmit.stderr && <Block title="Error" tone="danger">{failedSubmit.stderr}</Block>}
                      {failedSubmit.input !== undefined ? (
                        <>
                          <Block title="Input">{failedSubmit.input}</Block>
                          <div className="grid gap-2 sm:grid-cols-2">
                            <Block title="Your output" tone="danger">{failedSubmit.stdout || " "}</Block>
                            <Block title="Expected">{failedSubmit.expected_output}</Block>
                          </div>
                          {testcases.length < MAX_CASES && (
                            <Button variant="secondary" size="sm" onClick={() => addCase(failedSubmit.input)}>
                              <Plus aria-hidden className="size-4" /> Use as testcase
                            </Button>
                          )}
                        </>
                      ) : (
                        <p className="text-sm text-muted">
                          This hidden test is too large to show. Check edge cases: the smallest input, equal values, negatives, and the largest limits
                          {failedSubmit.status === "time_limit_exceeded" ? " — and look for a faster algorithm." : "."}
                        </p>
                      )}
                    </div>
                  )}
                  {result.kind === "submit" && accepted && (
                    <p className="text-sm text-success">All {result.total} tests passed, including hidden edge cases and large inputs.</p>
                  )}
                </div>
              )}
            </div>
          </section>
        </div>
      </div>
    </div>
  );
}
