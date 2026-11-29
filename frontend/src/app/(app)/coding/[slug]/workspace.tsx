"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import { ArrowLeft, Lightbulb, Play, RotateCcw, Send } from "lucide-react";
import { CodeEditor } from "@/components/coding/code-editor";
import { Alert, Badge, Button, Card, LoadState, Select, Textarea } from "@/components/ui";
import { api, errorMessage } from "@/lib/api";
import { useApi } from "@/lib/use-api";
import { cn, formatDate } from "@/lib/utils";

type Problem = {
  slug: string;
  title: string;
  statement: string;
  input_format: string;
  output_format: string;
  constraints: string;
  difficulty: "easy" | "medium" | "hard";
  topic: string;
  company: { slug: string; name: string } | null;
  starter_code: Record<string, string>;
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
  passed?: number;
  total?: number;
  results?: CaseResult[];
  stdout?: string;
  stderr?: string;
  compile_output?: string;
  time?: string | null;
  custom?: boolean;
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
const label = (s: string) => s.replace(/_/g, " ").replace(/\b\w/g, (c) => c.toUpperCase());

function Tabs<T extends string>({ value, onChange, items }: { value: T; onChange: (v: T) => void; items: { id: T; name: string }[] }) {
  return (
    <div role="tablist" className="flex gap-1 border-b border-border">
      {items.map((t) => (
        <button
          key={t.id}
          role="tab"
          type="button"
          aria-selected={value === t.id}
          onClick={() => onChange(t.id)}
          className={cn(
            "-mb-px border-b-2 px-3 py-2 text-sm",
            value === t.id ? "border-primary font-medium text-foreground" : "border-transparent text-muted hover:text-foreground",
          )}
        >
          {t.name}
        </button>
      ))}
    </div>
  );
}

function Pre({ title, children, tone }: { title: string; children: React.ReactNode; tone?: "danger" }) {
  return (
    <div>
      <p className="mb-1 text-xs text-muted">{title}</p>
      <pre className={cn("max-h-48 overflow-auto rounded bg-surface-muted p-2 font-mono text-sm whitespace-pre-wrap", tone === "danger" && "text-danger")}>
        {children}
      </pre>
    </div>
  );
}

export function CodingWorkspace({ slug }: { slug: string }) {
  const problem = useApi(() => api<Problem>(`/coding/problems/${slug}`), [slug]);
  const status = useApi(() => api<{ execution_available: boolean }>("/coding/status"));
  const history = useApi(() => api<Submission[]>(`/coding/problems/${slug}/submissions`), [slug]);
  const [language, setLanguage] = useState("python");
  const [code, setCode] = useState<Record<string, string>>({});
  const [plain, setPlain] = useState(false);
  const [leftTab, setLeftTab] = useState<"description" | "submissions" | "hint">("description");
  const [consoleTab, setConsoleTab] = useState<"testcase" | "result">("testcase");
  const [caseIndex, setCaseIndex] = useState(0); // sample index, or -1 for custom input
  const [customInput, setCustomInput] = useState("");
  const [result, setResult] = useState<RunResult | null>(null);
  const [feedback, setFeedback] = useState<Feedback | null>(null);
  const [busy, setBusy] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const draftKey = `pf-code-${slug}-${language}`;
  const p = problem.data;
  const source = code[language] ?? "";
  const canRun = !!status.data?.execution_available;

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

  const run = useCallback(
    async (kind: "run" | "submit" | "feedback") => {
      if (kind !== "feedback" && !canRun) return;
      setBusy(kind);
      setError(null);
      try {
        const custom = kind === "run" && caseIndex === -1;
        const body = { language, source_code: source, custom_input: custom ? customInput : undefined };
        if (kind === "feedback") {
          setFeedback(await api<Feedback>(`/coding/problems/${slug}/feedback`, { method: "POST", body }));
          setLeftTab("hint");
        } else {
          setConsoleTab("result");
          setResult({ ...(await api<Omit<RunResult, "kind">>(`/coding/problems/${slug}/${kind}`, { method: "POST", body })), kind });
          history.reload();
        }
      } catch (e) {
        setError(errorMessage(e));
      } finally {
        setBusy(null);
      }
    },
    [canRun, caseIndex, customInput, history, language, slug, source],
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

  const failed = result?.results?.find((c) => c.status !== "passed");
  const accepted = result && !result.custom && result.status === "accepted";

  return (
    <div className="space-y-3">
      <div className="flex flex-wrap items-center gap-2">
        <Link href="/coding" className="inline-flex items-center gap-1 text-sm text-muted hover:text-foreground">
          <ArrowLeft aria-hidden className="size-4" /> Problems
        </Link>
        <div className="ml-auto flex flex-wrap items-center gap-2">
          <Select aria-label="Language" className="w-32" value={language} onChange={(e) => setLanguage(e.target.value)}>
            {LANGUAGES.map((l) => <option key={l.id} value={l.id}>{l.name}</option>)}
          </Select>
          <Button variant="ghost" size="sm" onClick={() => edit(p.starter_code[language] ?? "")} title="Reset to starter code">
            <RotateCcw aria-hidden className="size-4" /> Reset
          </Button>
          <Button variant="secondary" disabled={!canRun} loading={busy === "run"} onClick={() => run("run")} title="Run (Ctrl+Enter)">
            <Play aria-hidden className="size-4" /> Run
          </Button>
          <Button disabled={!canRun} loading={busy === "submit"} onClick={() => run("submit")} title="Submit (Ctrl+Shift+Enter)">
            <Send aria-hidden className="size-4" /> Submit
          </Button>
        </div>
      </div>
      {!canRun && status.data && (
        <Alert tone="warning" title="Execution unavailable">No code runner is configured, so Run and Submit are disabled. Nothing is executed on the API server.</Alert>
      )}
      {error && <Alert tone="danger">{error}</Alert>}
      {(busy === "run" || busy === "submit") && (
        <p role="status" className="text-sm text-muted">
          Running your code in the sandbox… usually 5–15 seconds (longer if the free runner is busy).
        </p>
      )}

      <div className="grid gap-3 xl:grid-cols-[minmax(0,1fr)_minmax(0,1.25fr)]">
        {/* Left: description / submissions / hint */}
        <Card className="p-0">
          <div className="px-3 pt-1">
            <Tabs
              value={leftTab}
              onChange={setLeftTab}
              items={[
                { id: "description", name: "Description" },
                { id: "submissions", name: "Submissions" },
                { id: "hint", name: "Hint" },
              ]}
            />
          </div>
          <div className="no-scrollbar max-h-[calc(100vh-12rem)] overflow-y-auto p-4">
            {leftTab === "description" && (
              <>
                <h1 className="text-xl font-semibold">{p.title}</h1>
                <div className="mt-2 flex flex-wrap items-center gap-1.5 text-sm">
                  <span className={cn("font-medium capitalize", DIFF_TEXT[p.difficulty])}>{p.difficulty}</span>
                  <Badge>{p.topic}</Badge>
                  {p.company && <Badge tone="primary">Similar type: {p.company.name}</Badge>}
                </div>
                <p className="mt-4 text-sm leading-relaxed whitespace-pre-wrap">{p.statement}</p>
                <h2 className="mt-5 text-sm font-semibold">Input</h2>
                <p className="mt-1 text-sm whitespace-pre-wrap text-muted">{p.input_format}</p>
                <h2 className="mt-3 text-sm font-semibold">Output</h2>
                <p className="mt-1 text-sm whitespace-pre-wrap text-muted">{p.output_format}</p>
                {p.sample_tests.map((t, i) => (
                  <div key={i} className="mt-4">
                    <p className="text-sm font-semibold">Example {i + 1}</p>
                    <div className="mt-1 grid gap-2 sm:grid-cols-2">
                      <Pre title="Input">{t.input}</Pre>
                      <Pre title="Output">{t.expected_output}</Pre>
                    </div>
                  </div>
                ))}
                <h2 className="mt-5 text-sm font-semibold">Constraints</h2>
                <p className="mt-1 text-sm text-muted">{p.constraints}</p>
                <p className="mt-1 text-sm text-muted">Time limit: {p.time_limit_seconds}s per test</p>
                <p className="mt-4 text-xs text-muted">
                  Submit runs {p.sample_tests.length + p.hidden_test_count} tests ({p.hidden_test_count} hidden) and stops at the first failing one.
                  Original practice problem, not a real past question.
                </p>
              </>
            )}
            {leftTab === "submissions" && (
              <ul className="divide-y divide-border text-sm">
                {history.data?.length === 0 && <li className="py-2 text-muted">No runs yet.</li>}
                {history.data?.map((s) => (
                  <li key={s.id} className="flex items-center justify-between gap-2 py-2">
                    <span className={s.status === "accepted" ? "font-medium text-success" : "font-medium text-danger"}>{label(s.status)}</span>
                    <span className="text-muted">{s.kind} · {s.language} · {s.passed}/{s.total}</span>
                    <span className="text-xs text-muted">{formatDate(s.created_at)}</span>
                  </li>
                ))}
              </ul>
            )}
            {leftTab === "hint" && (
              <div className="space-y-3 text-sm">
                <p className="text-muted">Get a hint and a complexity estimate for the code in your editor. It never shows a full solution.</p>
                <Button variant="secondary" size="sm" loading={busy === "feedback"} onClick={() => run("feedback")}>
                  <Lightbulb aria-hidden className="size-4" /> Get hint
                </Button>
                {feedback && (
                  <>
                    <p className="whitespace-pre-wrap">{feedback.hint}</p>
                    <p>
                      Complexity estimate: <strong>{feedback.complexity.estimate}</strong>{" "}
                      <span className="text-muted">({feedback.complexity.method})</span>
                    </p>
                    <p className="text-xs text-muted">Source: {feedback.generated_by}. {feedback.disclaimer}</p>
                  </>
                )}
              </div>
            )}
          </div>
        </Card>

        {/* Right: editor + console */}
        <div className="space-y-3">
          <CodeEditor language={language} value={source} onChange={edit} plain={plain} height="440px" />
          <label className="flex items-center gap-2 text-xs text-muted">
            <input type="checkbox" checked={plain} onChange={(e) => setPlain(e.target.checked)} /> Plain text editor (screen readers, slow devices)
          </label>

          <Card className="p-0" aria-live="polite">
            <div className="px-3 pt-1">
              <Tabs
                value={consoleTab}
                onChange={setConsoleTab}
                items={[
                  { id: "testcase", name: "Testcase" },
                  { id: "result", name: "Test result" },
                ]}
              />
            </div>
            <div className="p-3">
              {consoleTab === "testcase" && (
                <>
                  <div className="mb-2 flex flex-wrap gap-1.5">
                    {p.sample_tests.map((_, i) => (
                      <Button key={i} size="sm" variant={caseIndex === i ? "secondary" : "ghost"} onClick={() => setCaseIndex(i)}>
                        Case {i + 1}
                      </Button>
                    ))}
                    <Button size="sm" variant={caseIndex === -1 ? "secondary" : "ghost"} onClick={() => setCaseIndex(-1)}>
                      Custom
                    </Button>
                  </div>
                  {caseIndex === -1 ? (
                    <Textarea
                      aria-label="Custom input"
                      className="min-h-24 font-mono"
                      placeholder="Type input here. Run uses it instead of the samples."
                      value={customInput}
                      onChange={(e) => setCustomInput(e.target.value)}
                    />
                  ) : (
                    <Pre title="Input (Run tests all examples)">{p.sample_tests[caseIndex]?.input}</Pre>
                  )}
                </>
              )}

              {consoleTab === "result" && !result && <p className="text-sm text-muted">Run or submit your code to see results here.</p>}
              {consoleTab === "result" && result && (
                <div className="space-y-3">
                  {result.custom ? (
                    <>
                      <p className={cn("text-lg font-semibold", result.status === "accepted" ? "text-success" : "text-danger")}>
                        {result.status === "accepted" ? "Finished" : label(result.status)}
                        {result.time && <span className="ml-2 text-sm font-normal text-muted">{result.time}s</span>}
                      </p>
                      {result.compile_output && <Pre title="Compile output" tone="danger">{result.compile_output}</Pre>}
                      {result.stderr && <Pre title="Error" tone="danger">{result.stderr}</Pre>}
                      <Pre title="Your output">{result.stdout || " "}</Pre>
                    </>
                  ) : (
                    <>
                      <p className={cn("text-lg font-semibold", accepted ? "text-success" : "text-danger")}>
                        {label(result.status)}
                        <span className="ml-2 text-sm font-normal text-muted">
                          {result.passed}/{result.total} testcases passed
                          {result.kind === "submit" && failed && ` · failed on test ${failed.case}${failed.hidden ? " (hidden)" : ""}`}
                        </span>
                      </p>
                      <div className="flex flex-wrap gap-1.5">
                        {result.results?.map((c) => (
                          <Badge key={c.case} tone={c.status === "passed" ? "success" : "danger"}>
                            Test {c.case}
                            {c.hidden ? " (hidden)" : ""}
                          </Badge>
                        ))}
                      </div>
                      {failed && !failed.hidden && (
                        <div className="space-y-2">
                          {failed.compile_output && <Pre title="Compile output" tone="danger">{failed.compile_output}</Pre>}
                          {failed.stderr && <Pre title="Error" tone="danger">{failed.stderr}</Pre>}
                          <Pre title="Input">{failed.input}</Pre>
                          <div className="grid gap-2 sm:grid-cols-2">
                            <Pre title="Your output">{failed.stdout || " "}</Pre>
                            <Pre title="Expected">{failed.expected_output}</Pre>
                          </div>
                        </div>
                      )}
                      {failed?.hidden && (
                        <p className="text-sm text-muted">Hidden test inputs are not shown. Check edge cases: smallest input, repeated values, the largest limits.</p>
                      )}
                    </>
                  )}
                </div>
              )}
            </div>
          </Card>
        </div>
      </div>
    </div>
  );
}
