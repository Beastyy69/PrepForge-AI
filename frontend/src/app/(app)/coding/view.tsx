"use client";

import Link from "next/link";
import { useMemo, useState } from "react";
import { BadgeCheck, Bot, CircleCheck, CircleDot, Search } from "lucide-react";
import { Alert, Badge, Card, Input, LoadState, PageHeader, Select } from "@/components/ui";
import { api } from "@/lib/api";
import { useApi } from "@/lib/use-api";

type Problem = {
  slug: string;
  title: string;
  difficulty: "easy" | "medium" | "hard";
  topic: string;
  origin: "authentic" | "ai_generated";
  source_name: string | null;
  solved: boolean;
  attempted: boolean;
  company: { slug: string; name: string } | null;
};
type ProblemList = {
  set_number: number;
  current_set: number;
  set_size: number;
  submitted_in_current_set: number;
  problems: Problem[];
  library: Problem[];
};
type Status = { execution_available: boolean; message: string | null };

// Full class names (Tailwind only generates classes it can see written out)
const DIFF_TEXT = { easy: "text-success", medium: "text-warning", hard: "text-danger" } as const;
const DIFF_ORDER = { easy: 0, medium: 1, hard: 2 };

export default function CodingPage() {
  const [tab, setTab] = useState<"set" | "library">("set");
  const [setNo, setSetNo] = useState<number | null>(null);
  const problems = useApi(
    () => api<ProblemList>("/coding/problems", { query: setNo ? { set: setNo } : {} }),
    [setNo],
  );
  const status = useApi(() => api<Status>("/coding/status"));
  const [q, setQ] = useState("");
  const [difficulty, setDifficulty] = useState("");
  const [topic, setTopic] = useState("");
  const [company, setCompany] = useState("");
  const [origin, setOrigin] = useState("");
  const [state, setState] = useState("");
  const [sort, setSort] = useState("default");

  const data = problems.data;
  const all = useMemo(() => (data ? (tab === "set" ? data.problems : data.library) : []), [data, tab]);
  const topics = useMemo(() => [...new Set(all.map((p) => p.topic))].sort(), [all]);
  const companies = useMemo(
    () => [...new Map(all.filter((p) => p.company).map((p) => [p.company!.slug, p.company!.name])).entries()].sort((a, b) => a[1].localeCompare(b[1])),
    [all],
  );

  const shown = useMemo(() => {
    const needle = q.trim().toLowerCase();
    const list = all.filter(
      (p) =>
        (!needle || p.title.toLowerCase().includes(needle) || p.topic.toLowerCase().includes(needle)) &&
        (!origin || p.origin === origin) &&
        (!difficulty || p.difficulty === difficulty) &&
        (!topic || p.topic === topic) &&
        (!company || (company === "general" ? !p.company : p.company?.slug === company)) &&
        (!state || (state === "solved" ? p.solved : state === "attempted" ? p.attempted && !p.solved : !p.attempted)),
    );
    if (sort === "difficulty") return [...list].sort((a, b) => DIFF_ORDER[a.difficulty] - DIFF_ORDER[b.difficulty]);
    if (sort === "title") return [...list].sort((a, b) => a.title.localeCompare(b.title));
    return list;
  }, [all, q, difficulty, topic, company, origin, state, sort]);

  const counts = (d: Problem["difficulty"]) => {
    const of = all.filter((p) => p.difficulty === d);
    return `${of.filter((p) => p.solved).length}/${of.length}`;
  };

  return (
    <>
      <PageHeader
        title="Coding practice"
        description="LeetCode and GeeksforGeeks classics plus original AI-written problems, in Python, C, C++ and Java. Read from standard input and print to standard output, like company online tests."
      />
      {status.data && !status.data.execution_available && (
        <Alert tone="warning" className="mb-4" title="Code execution is unavailable">
          No code runner is configured on this server, so code cannot be run or graded yet. You can still read problems and write code.
        </Alert>
      )}

      {data && (
        <div className="mb-4 flex flex-wrap items-center gap-2">
          <div role="tablist" aria-label="Problem lists" className="flex rounded-lg border border-border p-0.5">
            {([["set", `My set ${data.set_number}`], ["library", `All problems (${data.library.length})`]] as const).map(([key, text]) => (
              <button
                key={key}
                role="tab"
                type="button"
                aria-selected={tab === key}
                onClick={() => setTab(key)}
                className={`rounded-md px-3 py-1.5 text-sm font-medium ${tab === key ? "bg-primary-soft text-primary" : "text-muted hover:text-foreground"}`}
              >
                {text}
              </button>
            ))}
          </div>
          {tab === "set" && data.current_set > 1 && (
            <Select
              aria-label="Problem set"
              className="w-auto"
              value={String(data.set_number)}
              onChange={(e) => setSetNo(Number(e.target.value))}
            >
              {Array.from({ length: data.current_set }, (_, i) => data.current_set - i).map((n) => (
                <option key={n} value={n}>Set {n}{n === data.current_set ? " (current)" : ""}</option>
              ))}
            </Select>
          )}
        </div>
      )}

      {data && tab === "set" && (
        <Card className="mb-4 py-3">
          <div className="flex flex-wrap items-baseline justify-between gap-2 text-sm">
            <p>
              <span className="font-medium">Set {data.current_set} progress:</span>{" "}
              {data.submitted_in_current_set}/{data.set_size} problems submitted
            </p>
            <p className="text-xs text-muted">
              25 authentic classics + 25 AI-generated originals. Submit every problem (any result) to unlock set {data.current_set + 1}.
            </p>
          </div>
          <div className="mt-2 h-1.5 overflow-hidden rounded-full bg-surface-muted">
            <div
              className="h-full rounded-full bg-primary transition-[width]"
              style={{ width: `${(100 * data.submitted_in_current_set) / data.set_size}%` }}
            />
          </div>
        </Card>
      )}

      {all.length > 0 && (
        <div className="mb-4 grid gap-3 sm:grid-cols-4">
          <Card className="py-3">
            <p className="text-xs text-muted">Solved</p>
            <p className="text-2xl font-semibold">
              {all.filter((p) => p.solved).length}
              <span className="text-base text-muted">/{all.length}</span>
            </p>
          </Card>
          {(["easy", "medium", "hard"] as const).map((d) => (
            <Card key={d} className="py-3">
              <p className={`text-xs capitalize ${DIFF_TEXT[d]}`}>{d}</p>
              <p className="text-2xl font-semibold">{counts(d)}</p>
            </Card>
          ))}
        </div>
      )}

      <div className="mb-3 grid gap-2 sm:grid-cols-2 lg:grid-cols-[2fr_repeat(6,1fr)]">
        <label className="relative">
          <span className="sr-only">Search problems</span>
          <Search aria-hidden className="pointer-events-none absolute top-1/2 left-3 size-4 -translate-y-1/2 text-muted" />
          <Input className="pl-9" placeholder="Search title or topic" value={q} onChange={(e) => setQ(e.target.value)} />
        </label>
        <Select aria-label="Difficulty" value={difficulty} onChange={(e) => setDifficulty(e.target.value)}>
          <option value="">All difficulties</option>
          <option value="easy">Easy</option>
          <option value="medium">Medium</option>
          <option value="hard">Hard</option>
        </Select>
        <Select aria-label="Source" value={origin} onChange={(e) => setOrigin(e.target.value)}>
          <option value="">All sources</option>
          <option value="authentic">Authentic (LeetCode / GfG)</option>
          <option value="ai_generated">AI-generated</option>
        </Select>
        <Select aria-label="Topic" value={topic} onChange={(e) => setTopic(e.target.value)}>
          <option value="">All topics</option>
          {topics.map((t) => <option key={t} value={t}>{t}</option>)}
        </Select>
        <Select aria-label="Company" value={company} onChange={(e) => setCompany(e.target.value)}>
          <option value="">All companies</option>
          {companies.map(([slug, name]) => <option key={slug} value={slug}>{name}</option>)}
          <option value="general">General</option>
        </Select>
        <Select aria-label="Status" value={state} onChange={(e) => setState(e.target.value)}>
          <option value="">Any status</option>
          <option value="todo">Todo</option>
          <option value="attempted">Attempted</option>
          <option value="solved">Solved</option>
        </Select>
        <Select aria-label="Sort" value={sort} onChange={(e) => setSort(e.target.value)}>
          <option value="default">Default order</option>
          <option value="difficulty">Difficulty</option>
          <option value="title">Title A-Z</option>
        </Select>
      </div>

      <LoadState loading={problems.loading} error={problems.error} onRetry={problems.reload} />
      {data && (
        <Card className="overflow-x-auto p-0">
          <table className="w-full text-sm">
            <thead className="border-b border-border text-left text-xs text-muted">
              <tr>
                <th scope="col" className="w-12 px-4 py-2 font-medium">Status</th>
                <th scope="col" className="px-2 py-2 font-medium">Title</th>
                <th scope="col" className="hidden px-2 py-2 font-medium sm:table-cell">Source</th>
                <th scope="col" className="hidden px-2 py-2 font-medium lg:table-cell">Company type</th>
                <th scope="col" className="hidden px-2 py-2 font-medium md:table-cell">Topic</th>
                <th scope="col" className="px-4 py-2 font-medium">Difficulty</th>
              </tr>
            </thead>
            <tbody>
              {shown.map((p, i) => (
                <tr key={p.slug} className={i % 2 ? "bg-surface-muted/40" : undefined}>
                  <td className="px-4 py-2.5">
                    {p.solved ? (
                      <CircleCheck aria-label="Solved" className="size-4 text-success" />
                    ) : p.attempted ? (
                      <CircleDot aria-label="Attempted" className="size-4 text-warning" />
                    ) : (
                      <span className="sr-only">Todo</span>
                    )}
                  </td>
                  <td className="px-2 py-2.5">
                    <Link href={`/coding/problem?slug=${encodeURIComponent(p.slug)}`} className="font-medium hover:text-primary">{p.title}</Link>
                  </td>
                  <td className="hidden px-2 py-2.5 sm:table-cell">
                    {p.origin === "authentic" ? (
                      <span className="inline-flex items-center gap-1 text-xs text-primary" title={p.source_name ?? undefined}>
                        <BadgeCheck aria-hidden className="size-3.5" /> {(p.source_name ?? "Authentic").split(" · ")[0]}
                      </span>
                    ) : (
                      <span className="inline-flex items-center gap-1 text-xs text-warning">
                        <Bot aria-hidden className="size-3.5" /> AI-generated
                      </span>
                    )}
                  </td>
                  <td className="hidden px-2 py-2.5 lg:table-cell">
                    {p.company ? <Badge tone="primary">{p.company.name}</Badge> : <span className="text-muted">General</span>}
                  </td>
                  <td className="hidden px-2 py-2.5 text-muted md:table-cell">{p.topic}</td>
                  <td className={`px-4 py-2.5 capitalize ${DIFF_TEXT[p.difficulty]}`}>{p.difficulty}</td>
                </tr>
              ))}
              {shown.length === 0 && (
                <tr>
                  <td colSpan={6} className="px-4 py-8 text-center text-muted">No problems match these filters.</td>
                </tr>
              )}
            </tbody>
          </table>
        </Card>
      )}
      <p className="mt-3 text-xs text-muted">
        Authentic problems are well-known LeetCode / GeeksforGeeks classics, restated in our own words with a link to the original.
        AI-generated problems are original practice problems. Every problem has about 100 hidden tests whose answers are computed by a
        reference solution and cross-checked against a brute-force solution.
      </p>
    </>
  );
}
