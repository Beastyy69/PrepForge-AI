"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";
import { PolarAngleAxis, PolarGrid, PolarRadiusAxis, Radar, RadarChart, ResponsiveContainer } from "recharts";
import { Alert, Badge, Button, Card, CardTitle, LinkButton, LoadState, PageHeader, Stat } from "@/components/ui";
import { api, errorMessage } from "@/lib/api";
import { useApi } from "@/lib/use-api";

type PerQuestion = {
  position: number;
  kind: string;
  topic: string | null;
  question: string;
  answer: string;
  skipped: boolean;
  scores: Record<string, number | null>;
  overall: number;
  strengths: string[];
  improvements: string[];
  suggested_answer: string;
  generated_by: string;
};
type Report = {
  session: { interview_type: string; mode: string; provider: string };
  technical: {
    disclaimer: string;
    rubric: Record<string, string>;
    questions_answered: number;
    overall_practice_score: number | null;
    dimension_averages: Record<string, number>;
    strong_topics: string[];
    weak_topics: string[];
    per_question: PerQuestion[];
  };
  communication: { voice_answers: number; text_answers: number; average_words_per_minute: number | null; filler_words: Record<string, number>; average_answer_words: number; note: string };
  camera_observations: { metrics: Record<string, number> | null; note: string };
  improvement_plan: { area: string; action: string; current_average?: number }[];
};

const pct = (v: number) => `${Math.round(v * 100)}%`;

export function InterviewReport({ id }: { id: number }) {
  const router = useRouter();
  const { data: r, loading, error, reload } = useApi(() => api<Report>(`/interviews/${id}/report`), [id]);
  const [confirm, setConfirm] = useState(false);
  const [delError, setDelError] = useState<string | null>(null);

  if (!r) return <LoadState loading={loading} error={error} onRetry={reload} />;
  const t = r.technical;
  const radar = Object.entries(t.dimension_averages).map(([dim, value]) => ({ dim, value }));
  const cam = r.camera_observations.metrics;

  return (
    <>
      <PageHeader
        title={`Interview report`}
        description={`${r.session.interview_type} · ${r.session.mode} mode · feedback by ${r.session.provider}`}
        actions={
          <>
            <LinkButton href="/interviews" variant="secondary" size="sm">New interview</LinkButton>
            {confirm ? (
              <Button
                size="sm"
                variant="danger"
                onClick={async () => {
                  try {
                    await api(`/interviews/${id}`, { method: "DELETE" });
                    router.push("/interviews");
                  } catch (e) {
                    setDelError(errorMessage(e));
                  }
                }}
              >
                Confirm delete
              </Button>
            ) : (
              <Button size="sm" variant="ghost" onClick={() => setConfirm(true)}>Delete</Button>
            )}
          </>
        }
      />
      {delError && <Alert tone="danger" className="mb-4">{delError}</Alert>}
      <Alert tone="info" title="Practice feedback">{t.disclaimer}</Alert>

      <section aria-labelledby="tech" className="mt-6">
        <h2 id="tech" className="mb-3 text-lg font-semibold">1. Answer feedback</h2>
        <div className="grid gap-4 md:grid-cols-3">
          <Stat label="Practice score" value={t.overall_practice_score != null ? `${t.overall_practice_score} / 5` : "-"} hint="Average of rubric dimensions" />
          <Stat label="Questions answered" value={t.questions_answered} />
          <Card className="p-4">
            <p className="text-xs font-medium uppercase tracking-wide text-muted">Topics</p>
            <p className="mt-2 text-sm">Strong: {t.strong_topics.join(", ") || "-"}</p>
            <p className="text-sm">To improve: {t.weak_topics.join(", ") || "-"}</p>
          </Card>
        </div>
        {radar.length > 2 && (
          <Card className="mt-4">
            <CardTitle>Rubric averages (1-5)</CardTitle>
            <div className="h-64" role="img" aria-label={`Rubric averages: ${radar.map((d) => `${d.dim} ${d.value}`).join(", ")}`}>
              <ResponsiveContainer>
                <RadarChart data={radar}>
                  <PolarGrid />
                  <PolarAngleAxis dataKey="dim" tick={{ fontSize: 12, fill: "var(--muted)" }} />
                  <PolarRadiusAxis domain={[0, 5]} tickCount={6} tick={{ fontSize: 10 }} />
                  <Radar isAnimationActive={false} dataKey="value" stroke="var(--primary)" fill="var(--primary)" fillOpacity={0.25} />
                </RadarChart>
              </ResponsiveContainer>
            </div>
            <dl className="mt-2 grid gap-1 text-xs text-muted sm:grid-cols-2">
              {Object.entries(t.rubric).map(([k, v]) => (
                <div key={k}><dt className="inline font-medium capitalize text-foreground">{k}: </dt><dd className="inline">{v}</dd></div>
              ))}
            </dl>
          </Card>
        )}
        <ol className="mt-4 space-y-3">
          {t.per_question.map((q) => (
            <li key={q.position}>
              <Card>
                <div className="flex flex-wrap items-center gap-2">
                  <Badge tone="primary">{q.kind === "follow_up" ? "Follow-up" : "Question"}</Badge>
                  {q.topic && <Badge>{q.topic}</Badge>}
                  <span className="ml-auto text-sm font-medium">{q.skipped ? "Skipped" : `${q.overall}/5`}</span>
                </div>
                <p className="mt-2 font-medium">{q.question}</p>
                <p className="mt-2 whitespace-pre-wrap rounded bg-surface-muted p-2 text-sm">{q.answer || "(skipped)"}</p>
                {q.strengths.length > 0 && <p className="mt-2 text-sm"><strong>Strengths:</strong> {q.strengths.join(" ")}</p>}
                {q.improvements.length > 0 && <p className="mt-1 text-sm"><strong>Improve:</strong> {q.improvements.join(" ")}</p>}
                {q.suggested_answer && <p className="mt-1 text-sm text-muted">{q.suggested_answer}</p>}
              </Card>
            </li>
          ))}
        </ol>
      </section>

      <section aria-labelledby="plan" className="mt-8">
        <h2 id="plan" className="mb-3 text-lg font-semibold">2. Improvement plan</h2>
        <Card>
          <ul className="space-y-2 text-sm">
            {r.improvement_plan.map((p, i) => (
              <li key={i}>
                <strong className="capitalize">{p.area}</strong>
                {p.current_average != null && <span className="text-muted"> (avg {p.current_average})</span>}: {p.action}
              </li>
            ))}
          </ul>
        </Card>
      </section>

      <section aria-labelledby="comm" className="mt-8">
        <h2 id="comm" className="mb-3 text-lg font-semibold">3. Communication observations</h2>
        <Card className="text-sm">
          <p>Voice answers: {r.communication.voice_answers} · Typed answers: {r.communication.text_answers} · Average answer length: {r.communication.average_answer_words} words</p>
          {r.communication.average_words_per_minute != null && <p>Approximate speaking pace: {r.communication.average_words_per_minute} words per minute</p>}
          {Object.keys(r.communication.filler_words).length > 0 && (
            <p>Filler words: {Object.entries(r.communication.filler_words).map(([w, n]) => `"${w}" x${n}`).join(", ")}</p>
          )}
          <p className="mt-2 text-xs text-muted">{r.communication.note}</p>
        </Card>
      </section>

      <section aria-labelledby="cam" className="mt-8">
        <h2 id="cam" className="mb-3 text-lg font-semibold">4. Camera setup observations</h2>
        <Card className="text-sm">
          {cam ? (
            <ul className="space-y-1">
              <li>Face visible: {pct(cam.face_visible_ratio)} of checks</li>
              <li>Face well framed: {pct(cam.face_centered_ratio)}</li>
              <li>Low lighting: {pct(cam.low_light_ratio)}</li>
              <li>More than one face in frame: {pct(cam.multiple_faces_ratio)}</li>
              <li>Times out of frame for more than 3 s: {cam.interruptions}</li>
              {cam.looking_away_ratio != null && <li>Head turned away from the screen: {pct(cam.looking_away_ratio)}</li>}
              {cam.focus_reminders != null && <li>Focus reminders given: {cam.focus_reminders}</li>}
            </ul>
          ) : (
            <p className="text-muted">No camera check was used.</p>
          )}
          <p className="mt-2 text-xs text-muted">{r.camera_observations.note}</p>
        </Card>
      </section>
    </>
  );
}
