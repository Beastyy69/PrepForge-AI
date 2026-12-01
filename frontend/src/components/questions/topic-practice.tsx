"use client";

import { useState } from "react";
import { AnswerCheckBadge, AnswerSourceLine, type PatternBasis, PatternBasisLine } from "@/components/questions/provenance";
import { ReportWrongAnswer } from "@/components/questions/report-answer";
import { Alert, Badge, Button, Card, CardTitle, Input, Select } from "@/components/ui";
import { api, errorMessage } from "@/lib/api";

type Next = {
  kind: "variant" | "pool";
  question_id?: number;
  variant?: Record<string, unknown>;
  question_text: string;
  question_type: string;
  options: string[] | null;
  topic: string;
  answer_check_label: string | null;
  answer_source?: { title: string; url: string } | null;
  pattern_basis: PatternBasis[];
  pool_size?: number;
  unseen_left?: number;
};
type Checked = {
  is_correct: boolean;
  correct_option_index: number | null;
  numeric_answer: number | null;
  explanation: string | null;
};

/** One question at a time for a company topic: a fresh variant (maths) or a question this user hasn't seen yet. */
export function TopicPractice({ company, topics }: { company: string; topics: string[] }) {
  const [topic, setTopic] = useState(topics[0] ?? "");
  const [q, setQ] = useState<Next | null>(null);
  const [selected, setSelected] = useState<number | null>(null);
  const [numeric, setNumeric] = useState("");
  const [checked, setChecked] = useState<Checked | null>(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function next() {
    setBusy(true);
    setError(null);
    setChecked(null);
    setSelected(null);
    setNumeric("");
    try {
      setQ(await api<Next>("/practice/next", { query: { company, topic } }));
    } catch (e) {
      setQ(null);
      setError(errorMessage(e));
    } finally {
      setBusy(false);
    }
  }

  async function check() {
    if (!q) return;
    try {
      const answer = q.question_type === "mcq" ? { selected_option: selected } : { numeric_response: Number(numeric) };
      const ref = q.kind === "variant" ? { variant: q.variant } : { question_id: q.question_id };
      setChecked(await api<Checked>("/practice/check", { method: "POST", body: { ...ref, ...answer } }));
    } catch (e) {
      setError(errorMessage(e));
    }
  }

  return (
    <Card className="mt-6">
      <CardTitle>Practise a topic</CardTitle>
      <p className="mt-1 text-sm text-muted">
        Maths topics give you a brand-new variant every time. Other topics give you questions you haven&apos;t seen yet,
        with options in your own order.
      </p>
      <div className="mt-3 flex flex-wrap items-end gap-2">
        <Select aria-label="Topic" className="w-64" value={topic} onChange={(e) => setTopic(e.target.value)}>
          {topics.map((t) => (
            <option key={t} value={t}>{t}</option>
          ))}
        </Select>
        <Button size="sm" onClick={next} loading={busy}>{q ? "Next question" : "Start"}</Button>
      </div>
      {error && <Alert tone="warning" className="mt-3">{error}</Alert>}
      {q && (
        <div className="mt-4">
          <div className="mb-2 flex flex-wrap items-center gap-2">
            <Badge>{q.topic}</Badge>
            <AnswerCheckBadge text={q.answer_check_label} />
            {q.kind === "pool" && q.unseen_left !== undefined && (
              <span className="text-xs text-muted">{q.unseen_left} of {q.pool_size} not seen yet</span>
            )}
          </div>
          <p className="whitespace-pre-wrap font-medium">{q.question_text}</p>
          {q.question_type === "mcq" && q.options && (
            <fieldset className="mt-3 space-y-1.5">
              <legend className="sr-only">Options</legend>
              {q.options.map((opt, i) => (
                <label key={i} className="flex cursor-pointer items-center gap-2 rounded-lg border border-border px-3 py-2.5 text-sm transition-colors duration-150 hover:border-primary/40 hover:bg-surface-muted has-[:checked]:border-primary has-[:checked]:bg-primary-soft">
                  <input type="radio" name="topic-practice" checked={selected === i} disabled={checked !== null}
                    onChange={() => setSelected(i)} />
                  {opt}
                  {checked?.correct_option_index === i && <Badge tone="success" className="ml-auto">Correct answer</Badge>}
                </label>
              ))}
            </fieldset>
          )}
          {q.question_type === "numeric" && (
            <div className="mt-3 max-w-xs">
              <Input aria-label="Your answer" inputMode="decimal" value={numeric} disabled={checked !== null}
                onChange={(e) => setNumeric(e.target.value)} />
            </div>
          )}
          <div className="mt-3 flex items-center gap-2">
            <Button size="sm" onClick={check}
              disabled={checked !== null || (q.question_type === "mcq" ? selected === null : !Number.isFinite(Number(numeric)) || numeric.trim() === "")}>
              Check answer
            </Button>
            {checked && <Badge tone={checked.is_correct ? "success" : "danger"}>{checked.is_correct ? "Correct" : "Incorrect"}</Badge>}
          </div>
          {checked && (
            <div className="mt-3 rounded-md bg-surface-muted p-3 text-sm">
              {checked.numeric_answer != null && <p className="font-medium">Answer: {checked.numeric_answer}</p>}
              <p>{checked.explanation}</p>
            </div>
          )}
          <div className="mt-3 space-y-1">
            <AnswerSourceLine source={q.answer_source} />
            <PatternBasisLine basis={q.pattern_basis} />
            {q.kind === "pool" && q.question_id && <ReportWrongAnswer endpoint={`/questions/${q.question_id}/report`} />}
          </div>
        </div>
      )}
    </Card>
  );
}
