"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { PracticeNotice } from "@/components/questions/practice-notice";
import { TopicPractice } from "@/components/questions/topic-practice";
import { Alert, Badge, Button, Card, CardTitle, LinkButton, LoadState, PageHeader } from "@/components/ui";
import { api, errorMessage } from "@/lib/api";
import { useApi } from "@/lib/use-api";
import { CATEGORY_LABELS, label } from "@/lib/utils";

type Detail = {
  id: number;
  slug: string;
  name: string;
  description: string | null;
  official_careers_url: string | null;
  pattern_notes: string | null;
  pattern_verified: boolean;
  question_count: number;
  coding_problem_count: number;
  templates: { id: number; name: string; pattern_verified: boolean }[];
  topic_breakdown: { category: string; count: number }[];
  pattern_sources?: {
    id: number;
    topic: string | null;
    section: string | null;
    source_url: string;
    source_title: string;
    date_accessed: string;
    summary: string;
    confidence: string;
  }[];
  topic_map: {
    test_name: string;
    sources_note: string;
    sections: {
      name: string;
      category: string;
      topics: string[];
      observed?: { num_questions?: number; duration_minutes?: number; format?: string };
    }[];
  } | null;
};

export function CompanyDetail({ slug }: { slug: string }) {
  const router = useRouter();
  const { data: c, loading, error, reload } = useApi(() => api<Detail>(`/companies/${slug}`), [slug]);
  const [busy, setBusy] = useState<number | "interview" | null>(null);
  const [actionError, setActionError] = useState<string | null>(null);

  async function startTest(templateId: number) {
    setBusy(templateId);
    try {
      const attempt = await api<{ id: number }>("/assessments/attempts", { method: "POST", body: { template_id: templateId } });
      router.push(`/assessments/attempt?id=${attempt.id}`);
    } catch (e) {
      setActionError(errorMessage(e));
      setBusy(null);
    }
  }

  async function startInterview() {
    if (!c) return;
    setBusy("interview");
    try {
      const s = await api<{ id: number }>("/interviews", {
        method: "POST",
        body: { interview_type: "company", company_id: c.id, max_questions: 5 },
      });
      router.push(`/interviews/room?id=${s.id}`);
    } catch (e) {
      setActionError(errorMessage(e));
      setBusy(null);
    }
  }

  if (loading || error || !c) return <LoadState loading={loading} error={error ?? (!c ? "Not found" : null)} onRetry={reload} />;

  return (
    <>
      <PageHeader title={c.name} description={c.description ?? undefined} />
      <Alert tone="warning" title={c.pattern_verified ? "Section pattern confirmed by an official company page" : "Practice pattern, not an official test"}>
        {c.pattern_notes}
        {c.official_careers_url && (
          <>
            {" "}
            <a href={c.official_careers_url} target="_blank" rel="noopener noreferrer" className="text-primary underline">
              Official careers site
            </a>
          </>
        )}
      </Alert>
      {actionError && <Alert tone="danger" className="mt-4">{actionError}</Alert>}
      {c.topic_map && (
        <Card className="mt-6">
          <CardTitle>{c.topic_map.test_name}: sections and topics</CardTitle>
          <p className="mt-1 text-xs text-muted">{c.topic_map.sources_note}</p>
          <div className="mt-4 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            {c.topic_map.sections.map((s) => (
              <div key={s.name}>
                <h3 className="text-sm font-semibold">{s.name}</h3>
                {s.observed?.num_questions && (
                  <p className="text-xs text-muted">
                    Reported: ~{s.observed.num_questions} questions
                    {s.observed.duration_minutes ? ` in ~${s.observed.duration_minutes} min` : ""}
                  </p>
                )}
                <ul className="mt-2 flex flex-wrap gap-1.5">
                  {s.topics.map((t) => (
                    <li key={t}>
                      <Link
                        href={`/questions?company=${c.slug}&topic=${encodeURIComponent(t)}`}
                        className="inline-flex rounded-full bg-surface-muted px-2.5 py-1 text-xs hover:bg-primary-soft hover:text-primary"
                      >
                        {t}
                      </Link>
                    </li>
                  ))}
                </ul>
              </div>
            ))}
          </div>
        </Card>
      )}
      {c.topic_map && (
        <TopicPractice company={c.slug} topics={[...new Set(c.topic_map.sections.flatMap((s) => s.topics))]} />
      )}
      {(c.pattern_sources?.length ?? 0) > 0 && (
        <Card className="mt-6">
          <CardTitle>Where this pattern comes from</CardTitle>
          <p className="mt-1 text-xs text-muted">
            Only the pattern (sections, topics, counts, timing, format) is taken from these public pages, summarised in our
            own words. No question text is copied.
          </p>
          <ul className="mt-3 space-y-3">
            {c.pattern_sources?.map((p) => (
              <li key={p.id} className="text-sm">
                <a href={p.source_url} target="_blank" rel="noopener noreferrer" className="font-medium text-primary underline">
                  {p.source_title}
                </a>{" "}
                <Badge tone={p.confidence === "official" ? "success" : p.confidence === "single_report" ? "warning" : "neutral"}>
                  {p.confidence === "official" ? "Official" : p.confidence === "single_report" ? "Single report" : "Multiple reports"}
                </Badge>
                {(p.topic || p.section) && <span className="ml-1 text-xs text-muted">{p.topic ?? p.section}</span>}
                <p className="mt-0.5 text-muted">{p.summary}</p>
                <p className="text-xs text-muted">Accessed {p.date_accessed}</p>
              </li>
            ))}
          </ul>
        </Card>
      )}
      <div className="mt-6 grid gap-4 lg:grid-cols-3">
        <Card className="lg:col-span-2">
          <CardTitle>Practice tests</CardTitle>
          <ul className="mt-3 divide-y divide-border">
            {c.templates.map((t) => (
              <li key={t.id} className="flex items-center justify-between gap-3 py-3">
                <span className="text-sm font-medium">{t.name}</span>
                <Button size="sm" loading={busy === t.id} onClick={() => startTest(t.id)}>Start</Button>
              </li>
            ))}
            {c.templates.length === 0 && <li className="py-3 text-sm text-muted">No practice tests yet.</li>}
          </ul>
        </Card>
        <Card>
          <CardTitle>Question coverage</CardTitle>
          <p className="mt-1 text-sm text-muted">
            {c.question_count} tagged questions · {c.coding_problem_count} coding problems
          </p>
          <ul className="mt-3 space-y-1">
            {c.topic_breakdown.map((t) => (
              <li key={t.category} className="flex justify-between text-sm">
                <span>{label(CATEGORY_LABELS, t.category)}</span>
                <Badge>{t.count}</Badge>
              </li>
            ))}
          </ul>
          <div className="mt-4 flex flex-col gap-2">
            <LinkButton href={`/questions?company=${c.slug}`} variant="secondary" size="sm">Browse questions</LinkButton>
            <Button size="sm" variant="secondary" loading={busy === "interview"} onClick={startInterview}>
              Company-style interview
            </Button>
          </div>
        </Card>
      </div>
      <PracticeNotice />
    </>
  );
}
