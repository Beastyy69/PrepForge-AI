"use client";

import { Badge, Card, CardTitle, LoadState, Stat } from "@/components/ui";
import { api } from "@/lib/api";
import { useApi } from "@/lib/use-api";
import { SOURCE_LABELS, label } from "@/lib/utils";

type Overview = {
  users: { total: number; admins: number; disabled: number; new_7d: number };
  questions: {
    total: number; active: number; hidden: number; unreviewed: number; pattern_generated: number;
    by_source: Record<string, number>; by_answer_check: Record<string, number>;
  };
  activity: { attempts: number; attempts_7d: number; interviews: number; coding_submissions: number; resumes: number;
    companies: number; pattern_sources: number };
  open_reports: number;
  active_batch: { batch_number: number; size: number; served: number; utilization: number; threshold: number } | null;
};

const CHECK_LABELS: Record<string, string> = {
  code_computed: "Calculated by code",
  code_executed: "Code output",
  published_source: "Published source",
  ai_checked: "AI-checked",
  admin_verified: "Admin verified",
  none: "No check recorded",
};

/** Platform at a glance: users, question bank, activity, open reports and the active batch. */
export function OverviewPanel({ onOpen }: { onOpen: (tab: string) => void }) {
  const o = useApi(() => api<Overview>("/admin/overview"));
  if (!o.data) return <LoadState loading={o.loading} error={o.error} onRetry={o.reload} />;
  const { users, questions, activity, active_batch: batch } = o.data;
  const pct = batch ? Math.round(batch.utilization * 100) : 0;

  return (
    <div className="space-y-4">
      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
        <Stat label="Users" value={users.total} hint={`${users.admins} admin · ${users.new_7d} new this week · ${users.disabled} disabled`} />
        <Stat label="Questions" value={questions.total} hint={`${questions.active} live · ${questions.hidden} hidden · ${questions.unreviewed} not reviewed`} />
        <Stat label="Test attempts" value={activity.attempts} hint={`${activity.attempts_7d} in the last 7 days`} />
        <Stat label="Open reports" value={o.data.open_reports} hint="Wrong-answer reports waiting for review" />
      </div>

      <div className="grid grid-cols-1 gap-4 lg:grid-cols-3 *:min-w-0">
        <Card>
          <CardTitle>Active batch</CardTitle>
          {batch ? (
            <>
              <p className="mt-2 text-sm text-muted">Batch {batch.batch_number}: {batch.served} of {batch.size} questions used</p>
              <div className="mt-3 h-3 overflow-hidden rounded-full bg-surface-muted" role="progressbar" aria-valuenow={pct} aria-valuemin={0} aria-valuemax={100} aria-label="Batch utilization">
                <div className={pct >= batch.threshold * 100 ? "h-full bg-warning" : "h-full bg-primary"} style={{ width: `${pct}%` }} />
              </div>
              <p className="mt-2 text-xs text-muted">{pct}% used · next batch at {Math.round(batch.threshold * 100)}%</p>
            </>
          ) : (
            <p className="mt-2 text-sm text-muted">No active batch.</p>
          )}
          <button type="button" className="mt-3 text-sm text-primary underline" onClick={() => onOpen("pool")}>Open question pool</button>
        </Card>

        <Card>
          <CardTitle>Questions by source</CardTitle>
          <ul className="mt-3 space-y-2 text-sm">
            {Object.entries(questions.by_source).map(([k, n]) => (
              <li key={k} className="flex justify-between gap-2"><span>{label(SOURCE_LABELS, k)}</span><span className="font-medium">{n}</span></li>
            ))}
            <li className="flex justify-between gap-2 text-muted"><span>of which pattern-based, auto-generated</span><span>{questions.pattern_generated}</span></li>
          </ul>
        </Card>

        <Card>
          <CardTitle>How answers were checked</CardTitle>
          <ul className="mt-3 space-y-2 text-sm">
            {Object.entries(questions.by_answer_check).sort((a, b) => b[1] - a[1]).map(([k, n]) => (
              <li key={k} className="flex justify-between gap-2"><span>{CHECK_LABELS[k] ?? k}</span><span className="font-medium">{n}</span></li>
            ))}
          </ul>
        </Card>
      </div>

      <Card>
        <CardTitle>Activity</CardTitle>
        <div className="mt-3 flex flex-wrap gap-2">
          <Badge>{activity.interviews} interviews</Badge>
          <Badge>{activity.coding_submissions} coding submissions</Badge>
          <Badge>{activity.resumes} resumes</Badge>
          <Badge>{activity.companies} companies</Badge>
          <Badge>{activity.pattern_sources} pattern sources</Badge>
        </div>
      </Card>
    </div>
  );
}
