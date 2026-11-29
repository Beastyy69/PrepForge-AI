"use client";

import { ArrowRight } from "lucide-react";
import Link from "next/link";
import { Alert, Card, CardTitle, LinkButton, LoadState, Stat } from "@/components/ui";
import { api } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { useApi } from "@/lib/use-api";
import { CATEGORY_LABELS, label } from "@/lib/utils";

type Overview = {
  objective_assessments: {
    attempts: number;
    average_percentage: number | null;
    weak_topics: { topic: string; accuracy: number; category: string }[];
  };
  ai_practice_feedback: { completed_interviews: number };
  coding: { problems_solved: number };
};

type Ready = { integrations: Record<string, { is_mock?: boolean; available?: boolean; provider?: string }> };

export default function Dashboard() {
  const { user } = useAuth();
  const overview = useApi(() => api<Overview>("/analytics/overview"));
  const ready = useApi(() => api<Ready>("/health/ready"));
  const o = overview.data;
  const llmMock = ready.data?.integrations.llm?.is_mock;

  return (
    <>
      <h1 className="text-2xl font-semibold tracking-tight">Welcome, {user?.full_name.split(" ")[0]}</h1>
      <p className="mt-1 text-sm text-muted">Pick up where you left off or start something new.</p>

      {llmMock && (
        <Alert tone="info" className="mt-4" title="Demo AI mode">
          Interview questions and feedback come from the built-in mock provider (rule-based). Configure NVIDIA NIM in the
          backend .env for model-generated feedback.
        </Alert>
      )}

      <div className="mt-6">
        <LoadState loading={overview.loading} error={overview.error} onRetry={overview.reload} />
      </div>
      {o && (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <Stat label="Assessments taken" value={o.objective_assessments.attempts} />
          <Stat
            label="Average score"
            value={o.objective_assessments.average_percentage != null ? `${o.objective_assessments.average_percentage}%` : "-"}
            hint="Objective, auto-graded"
          />
          <Stat label="Interviews completed" value={o.ai_practice_feedback.completed_interviews} />
          <Stat label="Coding problems solved" value={o.coding.problems_solved} />
        </div>
      )}

      <div className="mt-6 grid gap-4 lg:grid-cols-3">
        <Card>
          <CardTitle>Take a timed test</CardTitle>
          <p className="mt-1 text-sm text-muted">Company-style practice sets or a custom drill.</p>
          <LinkButton href="/assessments" className="mt-4" size="sm">Start an assessment</LinkButton>
        </Card>
        <Card>
          <CardTitle>Practise an interview</CardTitle>
          <p className="mt-1 text-sm text-muted">Technical, HR, behavioural or based on your resume.</p>
          <LinkButton href="/interviews" className="mt-4" size="sm">Start an interview</LinkButton>
        </Card>
        <Card>
          <CardTitle>Focus areas</CardTitle>
          {o && o.objective_assessments.weak_topics.length > 0 ? (
            <ul className="mt-2 space-y-1 text-sm">
              {o.objective_assessments.weak_topics.slice(0, 4).map((t) => (
                <li key={t.topic} className="flex justify-between">
                  <span>{t.topic}</span>
                  <span className="text-danger">{t.accuracy}%</span>
                </li>
              ))}
            </ul>
          ) : (
            <p className="mt-1 text-sm text-muted">Weak topics appear after you answer at least 3 questions in a topic.</p>
          )}
          <Link href="/analytics" className="mt-4 inline-flex items-center gap-1 text-sm text-primary">
            View analytics <ArrowRight className="h-4 w-4" aria-hidden />
          </Link>
        </Card>
      </div>
      {o && o.objective_assessments.weak_topics[0] && (
        <p className="mt-4 text-sm text-muted">
          Suggestion: practise {label(CATEGORY_LABELS, o.objective_assessments.weak_topics[0].category)} in the{" "}
          <Link className="text-primary underline" href={`/questions?category=${o.objective_assessments.weak_topics[0].category}`}>
            question bank
          </Link>
          .
        </p>
      )}
    </>
  );
}
