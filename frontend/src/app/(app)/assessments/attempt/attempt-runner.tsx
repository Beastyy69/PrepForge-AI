"use client";

import { Flag } from "lucide-react";
import { useRouter } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import { Countdown } from "@/components/assessment/countdown";
import { Alert, Badge, Button, Card, Input, LoadState } from "@/components/ui";
import { api, errorMessage } from "@/lib/api";
import { cn } from "@/lib/utils";

type Item = {
  id: number;
  position: number;
  question_text: string;
  question_type: "mcq" | "numeric";
  options: string[] | null;
  topic: string;
  selected_option: number | null;
  numeric_response: number | null;
  marked_for_review: boolean;
  visited: boolean;
};
type State = {
  id: number;
  title: string;
  status: string;
  overall_remaining_seconds: number;
  negative_marks: number;
  marks_correct: number;
  sections: { position: number; name: string; status: string; question_count: number; answered_count: number }[];
  current_section: { position: number; name: string; remaining_seconds: number } | null;
  items: Item[];
};

export function AttemptRunner({ id }: { id: number }) {
  const router = useRouter();
  const [state, setState] = useState<State | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [current, setCurrent] = useState<number | null>(null);
  const [numeric, setNumeric] = useState("");
  const [busy, setBusy] = useState(false);
  const [confirming, setConfirming] = useState<"section" | "submit" | null>(null);

  const apply = useCallback(
    (next: State) => {
      if (next.status !== "in_progress") {
        router.replace(`/assessments/result?id=${id}`);
        return;
      }
      setState((prev) => {
        if (prev?.current_section && next.current_section && prev.current_section.position !== next.current_section.position) {
          setNotice(`"${prev.current_section.name}" has ended. Now on "${next.current_section.name}".`);
        }
        return next;
      });
    },
    [id, router],
  );

  const load = useCallback(async () => {
    try {
      apply(await api<State>(`/assessments/attempts/${id}`));
      setError(null);
    } catch (e) {
      setError(errorMessage(e));
    }
  }, [id, apply]);

  useEffect(() => {
    // eslint-disable-next-line react-hooks/set-state-in-effect -- initial load
    load();
  }, [load]);

  // Select the first question of the active section and tell the server we are viewing it.
  const items = state?.items ?? [];
  const item = items.find((i) => i.id === current) ?? items[0];
  useEffect(() => {
    if (!item) return;
    // eslint-disable-next-line react-hooks/set-state-in-effect -- sync local input with selected item
    setNumeric(item.numeric_response != null ? String(item.numeric_response) : "");
    if (item.id !== current) setCurrent(item.id);
    api<State>(`/assessments/attempts/${id}/items/${item.id}/view`, { method: "POST" })
      .then(apply)
      .catch(() => undefined);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [item?.id]);

  async function call(path: string, method: string, body?: object) {
    setBusy(true);
    try {
      apply(await api<State>(path, { method, body }));
      setError(null);
    } catch (e) {
      setError(errorMessage(e));
      load(); // resync (e.g. section closed on server)
    } finally {
      setBusy(false);
    }
  }

  const answer = (body: object) => item && call(`/assessments/attempts/${id}/items/${item.id}`, "PUT", body);

  if (!state) return <LoadState loading={!error} error={error} onRetry={load} />;
  const section = state.current_section;
  const isLastSection = section?.position === state.sections.length - 1;

  return (
    <div className="space-y-4">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold">{state.title}</h1>
          <p className="text-sm text-muted">
            +{state.marks_correct} correct{state.negative_marks ? `, -${state.negative_marks} wrong` : ""}, 0 unanswered
          </p>
        </div>
        <div className="flex gap-2">
          {section && <Countdown label="Section" seconds={section.remaining_seconds} syncKey={`${section.position}`} onExpire={load} />}
          <Countdown label="Total" seconds={state.overall_remaining_seconds} syncKey="total" onExpire={load} />
        </div>
      </div>

      <ol className="flex flex-wrap gap-2" aria-label="Sections">
        {state.sections.map((s) => (
          <li key={s.position}>
            <Badge tone={s.status === "active" ? "primary" : "neutral"}>
              {s.name} · {s.status === "active" ? `${s.answered_count}/${s.question_count}` : s.status}
            </Badge>
          </li>
        ))}
      </ol>

      {notice && <Alert tone="warning">{notice}</Alert>}
      {error && <Alert tone="danger">{error}</Alert>}

      <div className="grid gap-4 lg:grid-cols-[1fr_16rem]">
        {item && (
          <Card>
            <div className="mb-3 flex items-center justify-between">
              <p className="text-sm text-muted">Question {items.indexOf(item) + 1} of {items.length} · {item.topic}</p>
              {item.marked_for_review && <Badge tone="warning">Marked for review</Badge>}
            </div>
            <p className="whitespace-pre-wrap text-base font-medium">{item.question_text}</p>
            {item.question_type === "mcq" ? (
              <fieldset className="mt-4 space-y-2" disabled={busy}>
                <legend className="sr-only">Choose one answer</legend>
                {item.options?.map((opt, i) => (
                  <label
                    key={i}
                    className={cn(
                      "flex cursor-pointer items-center gap-3 rounded-md border px-3 py-2.5 text-sm",
                      item.selected_option === i ? "border-primary bg-primary-soft" : "border-border hover:bg-surface-muted",
                    )}
                  >
                    <input type="radio" name={`item-${item.id}`} checked={item.selected_option === i} onChange={() => answer({ selected_option: i })} />
                    {opt}
                  </label>
                ))}
              </fieldset>
            ) : (
              <form
                className="mt-4 flex max-w-sm gap-2"
                onSubmit={(e) => {
                  e.preventDefault();
                  if (numeric.trim() !== "" && !Number.isNaN(Number(numeric))) answer({ numeric_response: Number(numeric) });
                }}
              >
                <Input aria-label="Numeric answer" inputMode="decimal" value={numeric} onChange={(e) => setNumeric(e.target.value)} />
                <Button type="submit" variant="secondary" disabled={busy}>Save</Button>
              </form>
            )}
            <div className="mt-6 flex flex-wrap gap-2">
              <Button variant="secondary" size="sm" disabled={items.indexOf(item) === 0} onClick={() => setCurrent(items[items.indexOf(item) - 1].id)}>
                Previous
              </Button>
              <Button variant="secondary" size="sm" disabled={items.indexOf(item) === items.length - 1} onClick={() => setCurrent(items[items.indexOf(item) + 1].id)}>
                Next
              </Button>
              <Button variant="ghost" size="sm" onClick={() => answer({ marked_for_review: !item.marked_for_review })}>
                <Flag className="h-4 w-4" aria-hidden /> {item.marked_for_review ? "Unmark" : "Mark for review"}
              </Button>
              <Button variant="ghost" size="sm" onClick={() => answer({ clear: true })}>Clear answer</Button>
            </div>
          </Card>
        )}
        <Card>
          <h2 className="text-sm font-semibold">{section?.name}</h2>
          <ul className="mt-3 grid grid-cols-5 gap-2" aria-label="Question navigator">
            {items.map((q, i) => {
              const answered = q.selected_option != null || q.numeric_response != null;
              return (
                <li key={q.id}>
                  <button
                    type="button"
                    onClick={() => setCurrent(q.id)}
                    aria-current={q.id === item?.id ? "true" : undefined}
                    aria-label={`Question ${i + 1}${answered ? ", answered" : ""}${q.marked_for_review ? ", marked for review" : ""}`}
                    className={cn(
                      "h-9 w-full rounded-md border text-sm",
                      q.id === item?.id && "ring-2 ring-ring",
                      q.marked_for_review ? "border-warning bg-warning-soft" : answered ? "border-success bg-success-soft" : "border-border",
                    )}
                  >
                    {i + 1}
                  </button>
                </li>
              );
            })}
          </ul>
          <p className="mt-3 text-xs text-muted">Green: answered · Amber: marked for review</p>
          <div className="mt-4 space-y-2">
            {!isLastSection && (
              <Button variant="secondary" size="sm" className="w-full" onClick={() => setConfirming("section")}>Finish section</Button>
            )}
            <Button size="sm" className="w-full" onClick={() => setConfirming("submit")}>Submit test</Button>
          </div>
          {confirming && (
            <div className="mt-3 rounded-md border border-border p-3 text-sm" role="alertdialog" aria-label="Confirm">
              <p>
                {confirming === "section"
                  ? "You cannot return to this section after finishing it. Continue?"
                  : "Submit the whole test now? Unanswered questions score 0."}
              </p>
              <div className="mt-2 flex gap-2">
                <Button
                  size="sm"
                  loading={busy}
                  onClick={async () => {
                    const path = confirming === "section" ? "next-section" : "submit";
                    setConfirming(null);
                    if (path === "submit") {
                      await api(`/assessments/attempts/${id}/submit`, { method: "POST" }).catch((e) => setError(errorMessage(e)));
                      router.replace(`/assessments/result?id=${id}`);
                    } else {
                      await call(`/assessments/attempts/${id}/next-section`, "POST");
                      setCurrent(null);
                    }
                  }}
                >
                  Yes
                </Button>
                <Button size="sm" variant="secondary" onClick={() => setConfirming(null)}>Cancel</Button>
              </div>
            </div>
          )}
        </Card>
      </div>
    </div>
  );
}
