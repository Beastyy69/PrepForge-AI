"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { PracticeNotice } from "@/components/questions/practice-notice";
import { Alert, Badge, Button, Card, CardTitle, EmptyState, Field, Input, LoadState, PageHeader, Select } from "@/components/ui";
import { api, errorMessage } from "@/lib/api";
import { useApi } from "@/lib/use-api";
import { CATEGORY_LABELS, OBJECTIVE_CATEGORIES, formatDate, formatDuration, label } from "@/lib/utils";

type Template = {
  id: number;
  name: string;
  description: string | null;
  company: { name: string } | null;
  sections: { name: string; num_questions: number; duration_seconds: number }[];
  total_duration_seconds: number;
  total_questions: number;
  negative_marks: number;
  negative_marks_random?: boolean;
  negative_marks_if_on?: number;
  pattern_label: string;
};
type Attempt = { id: number; title: string; status: string; started_at: string; percentage: number | null; score: number | null; max_score: number | null };

export default function AssessmentsPage() {
  const router = useRouter();
  const templates = useApi(() => api<Template[]>("/assessments/templates"));
  const history = useApi(() => api<{ items: Attempt[] }>("/assessments/attempts", { query: { page_size: 20 } }));
  const [busy, setBusy] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [custom, setCustom] = useState({ category: "quantitative_aptitude", num: 5, minutes: 8, negative: "0" });

  async function start(body: object, key: string) {
    setBusy(key);
    setError(null);
    try {
      const attempt = await api<{ id: number }>("/assessments/attempts", { method: "POST", body });
      router.push(`/assessments/attempt?id=${attempt.id}`);
    } catch (e) {
      setError(errorMessage(e));
      setBusy(null);
    }
  }

  return (
    <>
      <PageHeader title="Assessments" description="Timed tests. Timers run on the server, so closing the tab does not pause them." />
      {error && <Alert tone="danger" className="mb-4">{error}</Alert>}

      <h2 className="mb-3 text-lg font-semibold">Practice sets</h2>
      <LoadState loading={templates.loading} error={templates.error} onRetry={templates.reload} />
      <ul className="grid gap-4 md:grid-cols-2">
        {templates.data?.map((t) => (
          <li key={t.id}>
            <Card className="flex h-full flex-col">
              <div className="flex flex-wrap items-start justify-between gap-2">
                <CardTitle>{t.name}</CardTitle>
                {t.company && <Badge tone="primary">{t.company.name}</Badge>}
              </div>
              <p className="mt-1 text-sm text-muted">{t.description}</p>
              <p className="mt-2 text-sm">
                {t.total_questions} questions · {formatDuration(t.total_duration_seconds)} ·{" "}
                {t.negative_marks_random
                  ? `negative marking varies: each attempt has either none or -${t.negative_marks_if_on} per wrong answer (shown when you start)`
                  : t.negative_marks ? `-${t.negative_marks} per wrong answer` : "no negative marking"}
              </p>
              <ul className="mt-2 flex flex-wrap gap-1.5">
                {t.sections.map((s) => (
                  <li key={s.name}><Badge>{s.name} ({Math.round(s.duration_seconds / 60)} min)</Badge></li>
                ))}
              </ul>
              <p className="mt-3 text-xs text-muted">{t.pattern_label}</p>
              <Button className="mt-4 self-start" size="sm" loading={busy === `t${t.id}`} onClick={() => start({ template_id: t.id }, `t${t.id}`)}>
                Start test
              </Button>
            </Card>
          </li>
        ))}
      </ul>

      <h2 className="mb-3 mt-8 text-lg font-semibold">Custom drill</h2>
      <Card>
        <form
          className="grid gap-3 sm:grid-cols-5 sm:items-end"
          onSubmit={(e) => {
            e.preventDefault();
            start(
              {
                title: `${label(CATEGORY_LABELS, custom.category)} drill`,
                sections: [{ name: label(CATEGORY_LABELS, custom.category), category: custom.category, num_questions: custom.num, duration_seconds: custom.minutes * 60 }],
                negative_marks: Number(custom.negative),
              },
              "custom",
            );
          }}
        >
          <Field label="Section" htmlFor="c-cat">
            <Select id="c-cat" value={custom.category} onChange={(e) => setCustom({ ...custom, category: e.target.value })}>
              {OBJECTIVE_CATEGORIES.map((c) => <option key={c} value={c}>{label(CATEGORY_LABELS, c)}</option>)}
            </Select>
          </Field>
          <Field label="Questions" htmlFor="c-num">
            <Input id="c-num" type="number" min={1} max={30} value={custom.num} onChange={(e) => setCustom({ ...custom, num: Number(e.target.value) })} />
          </Field>
          <Field label="Minutes" htmlFor="c-min">
            <Input id="c-min" type="number" min={1} max={120} value={custom.minutes} onChange={(e) => setCustom({ ...custom, minutes: Number(e.target.value) })} />
          </Field>
          <Field label="Negative marks" htmlFor="c-neg">
            <Select id="c-neg" value={custom.negative} onChange={(e) => setCustom({ ...custom, negative: e.target.value })}>
              <option value="0">None</option>
              <option value="0.25">-0.25</option>
              <option value="0.33">-0.33</option>
              <option value="1">-1</option>
            </Select>
          </Field>
          <Button type="submit" loading={busy === "custom"}>Start drill</Button>
        </form>
      </Card>

      <h2 className="mb-3 mt-8 text-lg font-semibold">History</h2>
      <LoadState loading={history.loading} error={history.error} onRetry={history.reload} />
      {history.data?.items.length === 0 && <EmptyState title="No attempts yet">Your completed tests will appear here.</EmptyState>}
      {!!history.data?.items.length && (
        <Card className="overflow-x-auto p-0">
          <table className="w-full text-sm">
            <thead className="border-b border-border text-left text-muted">
              <tr>
                <th scope="col" className="p-3 font-medium">Test</th>
                <th scope="col" className="p-3 font-medium">Started</th>
                <th scope="col" className="p-3 font-medium">Status</th>
                <th scope="col" className="p-3 font-medium">Score</th>
                <th scope="col" className="p-3"><span className="sr-only">Actions</span></th>
              </tr>
            </thead>
            <tbody>
              {history.data.items.map((a) => (
                <tr key={a.id} className="border-b border-border last:border-0">
                  <td className="p-3">{a.title}</td>
                  <td className="p-3 text-muted">{formatDate(a.started_at)}</td>
                  <td className="p-3">
                    <Badge tone={a.status === "in_progress" ? "warning" : "neutral"}>{a.status.replace("_", " ")}</Badge>
                  </td>
                  <td className="p-3">{a.score != null ? `${a.score} / ${a.max_score} (${a.percentage}%)` : "-"}</td>
                  <td className="p-3 text-right">
                    <Link className="text-primary underline" href={a.status === "in_progress" ? `/assessments/attempt?id=${a.id}` : `/assessments/result?id=${a.id}`}>
                      {a.status === "in_progress" ? "Resume" : "Review"}
                    </Link>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </Card>
      )}
      <PracticeNotice />
    </>
  );
}
