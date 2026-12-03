"use client";

import { CalendarClock, Layers, RotateCw, Sparkles } from "lucide-react";
import { useState } from "react";
import { Badge, Button, Card, Dialog, EmptyState, KpiCard, PageHeader, Progress, SectionTitle, Tabs, useToast } from "@/components/ui";
import { FLASHCARDS, type RevisionItem, TODAY_ISO, fmtDay } from "@/lib/mock/student";
import { useStudentStore } from "@/lib/mock/student-store";
import { cn } from "@/lib/utils";

export function RevisionPlanner() {
  const store = useStudentStore();
  const [tab, setTab] = useState<"due" | "upcoming" | "all">("due");
  const [session, setSession] = useState<RevisionItem | null>(null);
  const overdue = store.revision.filter((r) => r.due < TODAY_ISO);
  const due = store.revision.filter((r) => r.due <= TODAY_ISO).sort((a, b) => a.due.localeCompare(b.due));
  const upcoming = store.revision.filter((r) => r.due > TODAY_ISO).sort((a, b) => a.due.localeCompare(b.due));
  const list = tab === "due" ? due : tab === "upcoming" ? upcoming : [...store.revision].sort((a, b) => a.due.localeCompare(b.due));
  const cardsDue = due.reduce((a, r) => a + r.cards, 0);
  const avgConf = Math.round(store.revision.reduce((a, r) => a + r.confidence, 0) / store.revision.length);

  const next7 = Array.from({ length: 7 }, (_, i) => {
    const d = new Date(`${TODAY_ISO}T00:00:00`);
    d.setDate(d.getDate() + i);
    const iso = `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`;
    return { iso, count: store.revision.filter((r) => (i === 0 ? r.due <= iso : r.due === iso)).reduce((a, r) => a + r.cards, 0) };
  });
  const maxCount = Math.max(...next7.map((d) => d.count), 1);

  return (
    <>
      <PageHeader
        eyebrow="Revision planner"
        title="Revise just before you'd forget"
        description="Spaced repetition schedules each topic based on how confidently you recalled it last time."
        actions={
          due.length > 0 && (
            <Button onClick={() => setSession(due[0])}>
              <Sparkles className="h-4 w-4" /> Start today&apos;s revision ({cardsDue} cards)
            </Button>
          )
        }
      />
      <div className="mb-4 grid gap-4 sm:grid-cols-2 xl:grid-cols-4">
        <KpiCard label="Due today" value={due.length} hint={`${cardsDue} flashcards · ~${Math.round(cardsDue * 0.6)} min`} icon={CalendarClock} />
        <KpiCard label="Overdue" value={overdue.length} hint={overdue.length ? "Do these first" : "All caught up"} icon={RotateCw} />
        <KpiCard label="Topics in rotation" value={store.revision.length} hint={`${store.revision.reduce((a, r) => a + r.cards, 0)} cards total`} icon={Layers} />
        <KpiCard label="Average recall" value={`${avgConf}%`} hint="Confidence across topics" icon={Sparkles} />
      </div>

      <div className="grid gap-4 xl:grid-cols-[1fr_340px]">
        <Card>
          <Tabs
            label="Revision lists"
            value={tab}
            onChange={setTab}
            className="mb-4"
            items={[
              { value: "due", label: "Due now", count: due.length },
              { value: "upcoming", label: "Upcoming", count: upcoming.length },
              { value: "all", label: "All topics", count: store.revision.length },
            ]}
          />
          {list.length === 0 ? (
            <EmptyState icon={Sparkles} title="Nothing due — you're all caught up">
              Your next revision is on {upcoming[0] ? fmtDay(upcoming[0].due) : "—"}.
            </EmptyState>
          ) : (
            <ul className="divide-y divide-border">
              {list.map((r) => {
                const late = r.due < TODAY_ISO;
                return (
                  <li key={r.id} className="flex flex-col gap-3 py-3.5 sm:flex-row sm:items-center">
                    <div className="min-w-0 flex-1">
                      <p className="flex flex-wrap items-center gap-2 text-sm font-medium">
                        {r.topic}
                        {late && <Badge tone="danger">Overdue</Badge>}
                        {r.due === TODAY_ISO && <Badge tone="primary">Today</Badge>}
                      </p>
                      <p className="mt-0.5 text-xs text-muted">
                        {r.subject} · {r.cards} cards · interval {r.intervalDays}d · last revised {fmtDay(r.lastRevised, { day: "numeric", month: "short" })}
                      </p>
                    </div>
                    <div className="flex items-center gap-3">
                      <div className="w-28">
                        <div className="flex justify-between text-[11px] text-muted">
                          <span>Recall</span>
                          <span className="tnum">{r.confidence}%</span>
                        </div>
                        <Progress value={r.confidence} tone={r.confidence < 50 ? "danger" : r.confidence < 70 ? "warning" : "success"} className="mt-1" label={`${r.topic} recall`} />
                      </div>
                      <span className="w-20 text-right text-xs text-muted">{r.due > TODAY_ISO ? fmtDay(r.due, { day: "numeric", month: "short" }) : ""}</span>
                      <Button size="sm" variant={r.due <= TODAY_ISO ? "primary" : "secondary"} onClick={() => setSession(r)}>
                        Revise
                      </Button>
                    </div>
                  </li>
                );
              })}
            </ul>
          )}
        </Card>
        <Card>
          <SectionTitle title="Next 7 days" description="Flashcards scheduled per day" />
          <ul className="space-y-2.5">
            {next7.map((d, i) => (
              <li key={d.iso} className="flex items-center gap-3 text-sm">
                <span className={cn("w-16 shrink-0 text-xs", i === 0 ? "font-semibold text-primary" : "text-muted")}>{i === 0 ? "Today" : fmtDay(d.iso, { weekday: "short", day: "numeric" })}</span>
                <div className="h-2 flex-1 overflow-hidden rounded-full bg-surface-muted">
                  <div className="h-full rounded-full bg-primary" style={{ width: `${(d.count / maxCount) * 100}%` }} />
                </div>
                <span className="w-8 text-right text-xs tnum">{d.count}</span>
              </li>
            ))}
          </ul>
          <p className="mt-5 rounded-xl bg-surface-muted/70 p-3 text-xs leading-relaxed text-muted">
            Rate each card honestly. “Easy” pushes a topic out up to 2× its interval; “Forgot” brings it back tomorrow.
          </p>
        </Card>
      </div>
      <ReviewSession item={session} onClose={() => setSession(null)} />
    </>
  );
}

function ReviewSession({ item, onClose }: { item: RevisionItem | null; onClose: () => void }) {
  const store = useStudentStore();
  const toast = useToast();
  const [index, setIndex] = useState(0);
  const [flipped, setFlipped] = useState(false);
  const [scores, setScores] = useState<number[]>([]);
  const cards = item ? (FLASHCARDS[item.id] ?? [
    { front: `Key formula: ${item.topic}`, back: "Recall the formula, its conditions and one typical exam trap." },
    { front: `Common mistake in ${item.topic}`, back: "State the mistake and the check that prevents it." },
    { front: `${item.topic}: one-line summary`, back: "Explain the idea as you would to a classmate in one sentence." },
  ]) : [];

  function close() {
    onClose();
    setIndex(0);
    setFlipped(false);
    setScores([]);
  }

  function rate(score: number) {
    const next = [...scores, score];
    if (index + 1 >= cards.length) {
      const avg = Math.round(next.reduce((a, b) => a + b, 0) / next.length);
      if (item) store.reviewRevision(item.id, avg);
      toast({ title: `${item?.topic} revised`, description: avg >= 80 ? "Strong recall — next review pushed further out." : avg >= 60 ? "Good — scheduled at a slightly longer interval." : "Scheduled again for tomorrow." });
      close();
      return;
    }
    setScores(next);
    setIndex(index + 1);
    setFlipped(false);
  }

  const card = cards[index];
  return (
    <Dialog open={!!item} onClose={close} title={item?.topic ?? ""} description={item ? `${item.subject} · card ${index + 1} of ${cards.length}` : undefined} size="md">
      {card && (
        <div>
          <Progress value={(index / cards.length) * 100} className="mb-4" label="Session progress" />
          <button
            type="button"
            onClick={() => setFlipped((f) => !f)}
            className="grid min-h-48 w-full place-items-center rounded-2xl border border-border bg-gradient-to-br from-surface to-surface-muted p-6 text-center transition-shadow hover:shadow-pop"
            aria-label={flipped ? "Show question side" : "Reveal answer"}
          >
            <div>
              <p className="text-[11px] font-semibold uppercase tracking-wider text-muted">{flipped ? "Answer" : "Recall"}</p>
              <p className="mt-2 text-lg font-medium leading-snug">{flipped ? card.back : card.front}</p>
              {!flipped && <p className="mt-4 text-xs text-muted">Tap or press Enter to reveal</p>}
            </div>
          </button>
          {flipped ? (
            <div className="mt-4 grid grid-cols-3 gap-2">
              <Button variant="secondary" onClick={() => rate(30)} className="border-danger/40 text-danger">
                Forgot
              </Button>
              <Button variant="secondary" onClick={() => rate(65)}>
                Hard
              </Button>
              <Button onClick={() => rate(95)}>Easy</Button>
            </div>
          ) : (
            <Button className="mt-4 w-full" variant="secondary" onClick={() => setFlipped(true)}>
              Show answer
            </Button>
          )}
        </div>
      )}
    </Dialog>
  );
}
