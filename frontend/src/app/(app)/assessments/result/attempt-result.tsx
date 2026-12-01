"use client";

import { useState } from "react";
import { PracticeNotice } from "@/components/questions/practice-notice";
import { AnswerCheckBadge, AnswerSourceLine, type PatternBasis, PatternBasisLine } from "@/components/questions/provenance";
import { ReportWrongAnswer } from "@/components/questions/report-answer";
import { Badge, Card, CardTitle, LinkButton, LoadState, PageHeader, Select, Stat } from "@/components/ui";
import { api } from "@/lib/api";
import { useApi } from "@/lib/use-api";
import { cn, formatDate } from "@/lib/utils";

type ResultItem = {
  id: number;
  position: number;
  section: string;
  question_text: string;
  question_type: string;
  options: string[] | null;
  topic: string;
  selected_option: number | null;
  numeric_response: number | null;
  correct_option_index: number | null;
  numeric_answer: number | null;
  is_correct: boolean | null;
  marks_awarded: number;
  time_spent_seconds: number;
  explanation: string | null;
  answer_check_label: string | null;
  answer_source: { title: string; url: string } | null;
  pattern_basis: PatternBasis[];
  is_variant: boolean;
};
type Result = {
  title: string;
  status: string;
  submitted_at: string;
  score: number;
  max_score: number;
  percentage: number;
  correct_count: number;
  wrong_count: number;
  unanswered_count: number;
  scoring_rules: { marks_correct: number; negative_marks: number; note: string };
  sections: { name: string; score: number; correct: number; total: number }[];
  topics: { topic: string; accuracy: number | null; correct: number; attempted: number; total: number; time_seconds: number }[];
  items: ResultItem[];
};

export function AttemptResult({ id }: { id: number }) {
  const { data: r, loading, error, reload } = useApi(() => api<Result>(`/assessments/attempts/${id}/result`), [id]);
  const [filter, setFilter] = useState("all");
  if (!r) return <LoadState loading={loading} error={error} onRetry={reload} />;

  const items = r.items.filter((i) =>
    filter === "all" ? true : filter === "wrong" ? i.is_correct === false : filter === "unanswered" ? i.is_correct === null : i.is_correct,
  );

  return (
    <>
      <PageHeader
        title={`Results: ${r.title}`}
        description={`${r.status === "auto_submitted" ? "Auto-submitted when time ran out" : "Submitted"} · ${formatDate(r.submitted_at)}`}
        actions={<LinkButton href="/assessments" variant="secondary" size="sm">Back to assessments</LinkButton>}
      />
      <div className="grid gap-4 sm:grid-cols-4">
        <Stat label="Score" value={`${r.score} / ${r.max_score}`} hint={`${r.percentage}%`} />
        <Stat label="Correct" value={r.correct_count} />
        <Stat label="Wrong" value={r.wrong_count} />
        <Stat label="Unanswered" value={r.unanswered_count} />
      </div>
      <p className="mt-2 text-xs text-muted">
        {r.scoring_rules.note} +{r.scoring_rules.marks_correct} per correct answer
        {r.scoring_rules.negative_marks ? `, -${r.scoring_rules.negative_marks} per wrong answer` : ""}.
      </p>

      <div className="mt-6 grid gap-4 lg:grid-cols-2">
        <Card>
          <CardTitle>By section</CardTitle>
          <table className="mt-2 w-full text-sm">
            <tbody>
              {r.sections.map((s) => (
                <tr key={s.name} className="border-b border-border last:border-0">
                  <td className="py-2">{s.name}</td>
                  <td className="py-2 text-right">{s.correct}/{s.total} correct</td>
                  <td className="py-2 text-right font-medium">{Math.round(s.score * 100) / 100}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </Card>
        <Card>
          <CardTitle>By topic</CardTitle>
          <table className="mt-2 w-full text-sm">
            <thead className="text-left text-muted">
              <tr><th className="py-1 font-medium">Topic</th><th className="py-1 text-right font-medium">Accuracy</th><th className="py-1 text-right font-medium">Time</th></tr>
            </thead>
            <tbody>
              {r.topics.map((t) => (
                <tr key={t.topic} className="border-t border-border">
                  <td className="py-2">{t.topic}</td>
                  <td className="py-2 text-right">{t.accuracy != null ? `${t.accuracy}%` : "not attempted"}</td>
                  <td className="py-2 text-right">{Math.round(t.time_seconds)}s</td>
                </tr>
              ))}
            </tbody>
          </table>
        </Card>
      </div>

      <div className="mb-3 mt-8 flex items-center justify-between">
        <h2 className="text-lg font-semibold">Review answers</h2>
        <Select aria-label="Filter answers" className="w-44" value={filter} onChange={(e) => setFilter(e.target.value)}>
          <option value="all">All</option>
          <option value="wrong">Wrong</option>
          <option value="unanswered">Unanswered</option>
          <option value="correct">Correct</option>
        </Select>
      </div>
      <ul className="space-y-3">
        {items.map((i) => (
          <li key={i.id}>
            <Card>
              <div className="mb-2 flex flex-wrap items-center gap-2 text-sm">
                <span className="text-muted">Q{i.position + 1} · {i.section} · {i.topic} · {Math.round(i.time_spent_seconds)}s</span>
                <Badge tone={i.is_correct ? "success" : i.is_correct === false ? "danger" : "neutral"} className="ml-auto">
                  {i.is_correct ? "Correct" : i.is_correct === false ? "Wrong" : "Unanswered"} ({i.marks_awarded >= 0 ? "+" : ""}{i.marks_awarded})
                </Badge>
              </div>
              <p className="whitespace-pre-wrap font-medium">{i.question_text}</p>
              {i.options ? (
                <ul className="mt-2 space-y-1 text-sm">
                  {i.options.map((o, idx) => (
                    <li
                      key={idx}
                      className={cn(
                        "rounded px-2 py-1",
                        idx === i.correct_option_index && "bg-success-soft",
                        idx === i.selected_option && idx !== i.correct_option_index && "bg-danger-soft",
                      )}
                    >
                      {o}
                      {idx === i.correct_option_index && <span className="sr-only"> (correct answer)</span>}
                      {idx === i.selected_option && <span className="ml-2 text-xs text-muted">your answer</span>}
                    </li>
                  ))}
                </ul>
              ) : (
                <p className="mt-2 text-sm">Your answer: {i.numeric_response ?? "-"} · Correct: {i.numeric_answer}</p>
              )}
              {i.explanation && <p className="mt-2 rounded bg-surface-muted p-2 text-sm">{i.explanation}</p>}
              <div className="mt-2 space-y-1">
                <div className="flex flex-wrap items-center gap-2">
                  <AnswerCheckBadge text={i.answer_check_label} />
                  {i.is_variant && <span className="text-xs text-muted">Fresh variant generated for this attempt</span>}
                </div>
                <AnswerSourceLine source={i.answer_source} />
                <PatternBasisLine basis={i.pattern_basis} />
                <ReportWrongAnswer endpoint={`/assessments/attempts/${id}/items/${i.id}/report`} />
              </div>
            </Card>
          </li>
        ))}
      </ul>
      <PracticeNotice />
    </>
  );
}
