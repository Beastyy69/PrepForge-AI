"use client";

import { useState } from "react";
import { Alert, Badge, Button, Card, CardTitle, Field, Input, LoadState, Select, Textarea } from "@/components/ui";
import { api, errorMessage } from "@/lib/api";
import { useApi } from "@/lib/use-api";

type Source = {
  id: number; topic: string | null; section: string | null; source_url: string; source_title: string;
  date_accessed: string; summary: string; confidence: string; observed: { documented_topics?: string[] } | null;
};
type Company = {
  slug: string; name: string; pattern_verified: boolean; question_count: number;
  topic_map: { test_name?: string; sections?: { name: string; topics: string[] }[] } | null;
  pattern_sources: Source[];
};

const CONF_TONE: Record<string, "success" | "primary" | "warning"> = {
  official: "success", multiple_reports: "primary", single_report: "warning",
};

/** Company pattern sources and the topics each one documents (these drive authentic generation). */
export function CompaniesPanel() {
  const companies = useApi(() => api<{ slug: string; name: string }[]>("/companies"));
  const [slug, setSlug] = useState("");
  const current = slug || companies.data?.[0]?.slug || "";
  const detail = useApi(() => (current ? api<Company>(`/companies/${current}`) : Promise.resolve(null)), [current]);

  const c = detail.data;
  const strongTopics = new Set(
    (c?.pattern_sources ?? [])
      .filter((s) => s.confidence !== "single_report")
      .flatMap((s) => [...(s.observed?.documented_topics ?? []), ...(s.topic ? [s.topic] : [])]),
  );
  const allTopics = [...new Set((c?.topic_map?.sections ?? []).flatMap((s) => s.topics))];

  return (
    <div className="space-y-4">
      <Card>
        <div className="flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
          <div>
            <CardTitle>Companies and pattern sources</CardTitle>
            <p className="mt-1 text-sm text-muted">
              Authentic questions are generated only for topics that an official or multiple-reports source names.
            </p>
          </div>
          <Select aria-label="Company" className="sm:w-64" value={current} onChange={(e) => setSlug(e.target.value)}>
            {companies.data?.map((x) => <option key={x.slug} value={x.slug}>{x.name}</option>)}
          </Select>
        </div>
        <LoadState loading={detail.loading && !c} error={detail.error} onRetry={detail.reload} />
        {c && (
          <>
            <p className="mt-3 text-sm">
              <span className="font-medium">{c.topic_map?.test_name ?? c.name}</span> · {c.question_count} questions ·{" "}
              {strongTopics.size} of {allTopics.length} topics documented by a strong source
              {c.pattern_verified && <Badge tone="success" className="ml-2">pattern confirmed by an official page</Badge>}
            </p>
            <div className="mt-3 flex flex-wrap gap-1.5">
              {allTopics.map((t) => (
                <Badge key={t} tone={strongTopics.has(t) ? "success" : "neutral"}>{t}</Badge>
              ))}
            </div>
            <ul className="mt-4 space-y-3">
              {c.pattern_sources.map((s) => (
                <li key={s.id} className="rounded-md border border-border p-3 text-sm">
                  <div className="flex flex-wrap items-center gap-2">
                    <a href={s.source_url} target="_blank" rel="noopener noreferrer" className="font-medium text-primary underline">{s.source_title}</a>
                    <Badge tone={CONF_TONE[s.confidence] ?? "neutral"}>{s.confidence.replace("_", " ")}</Badge>
                    {s.section && <Badge>{s.section}</Badge>}
                    <span className="text-xs text-muted">read {s.date_accessed}</span>
                  </div>
                  <p className="mt-1 text-muted">{s.summary}</p>
                  <p className="mt-1 text-xs">
                    Documented topics:{" "}
                    {(s.observed?.documented_topics ?? []).length ? s.observed!.documented_topics!.join(", ") : <span className="text-muted">none</span>}
                  </p>
                </li>
              ))}
            </ul>
          </>
        )}
      </Card>
      {c && <AddSource company={c} topics={allTopics} onAdded={detail.reload} />}
    </div>
  );
}

function AddSource({ company, topics, onAdded }: { company: Company; topics: string[]; onAdded: () => void }) {
  const [picked, setPicked] = useState<string[]>([]);
  const [msg, setMsg] = useState<{ tone: "success" | "danger"; text: string } | null>(null);
  const [busy, setBusy] = useState(false);

  async function submit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const form = e.currentTarget;
    const f = new FormData(form);
    setBusy(true);
    try {
      await api(`/companies/${company.slug}/pattern-sources`, {
        method: "POST",
        body: {
          source_url: String(f.get("url")),
          source_title: String(f.get("title")),
          confidence: String(f.get("confidence")),
          summary: String(f.get("summary")),
          section: f.get("section") ? String(f.get("section")) : null,
          date_accessed: new Date().toISOString().slice(0, 10),
          observed: { documented_topics: picked },
        },
      });
      setMsg({ tone: "success", text: "Source added." });
      form.reset();
      setPicked([]);
      onAdded();
    } catch (err) {
      setMsg({ tone: "danger", text: errorMessage(err) });
    } finally {
      setBusy(false);
    }
  }

  return (
    <Card>
      <CardTitle>Add a pattern source for {company.name}</CardTitle>
      <p className="mt-1 text-sm text-muted">
        Only record facts the page states (sections, topics, counts, timing) in your own words. Never paste the page&apos;s questions.
      </p>
      {msg && <Alert tone={msg.tone} className="mt-3">{msg.text}</Alert>}
      <form onSubmit={submit} className="mt-3 grid gap-3 sm:grid-cols-2">
        <Field label="Page URL" htmlFor="ps-url"><Input id="ps-url" name="url" type="url" required /></Field>
        <Field label="Page title" htmlFor="ps-title"><Input id="ps-title" name="title" required minLength={3} maxLength={300} /></Field>
        <Field label="Confidence" htmlFor="ps-conf">
          <Select id="ps-conf" name="confidence" defaultValue="multiple_reports">
            <option value="official">Official (company&apos;s own page)</option>
            <option value="multiple_reports">Multiple reports (prep guide)</option>
            <option value="single_report">Single report (one candidate)</option>
          </Select>
        </Field>
        <Field label="Section (optional)" htmlFor="ps-sec">
          <Select id="ps-sec" name="section" defaultValue="">
            <option value="">Whole test</option>
            {(company.topic_map?.sections ?? []).map((s) => <option key={s.name} value={s.name}>{s.name}</option>)}
          </Select>
        </Field>
        <div className="sm:col-span-2">
          <Field label="Summary of the pattern (your own words)" htmlFor="ps-sum"><Textarea id="ps-sum" name="summary" required minLength={10} maxLength={2000} /></Field>
        </div>
        <fieldset className="sm:col-span-2">
          <legend className="text-sm font-medium">Topics this page names</legend>
          <div className="mt-2 flex flex-wrap gap-x-4 gap-y-2">
            {topics.map((t) => (
              <label key={t} className="flex items-center gap-1.5 text-sm">
                <input
                  type="checkbox"
                  checked={picked.includes(t)}
                  onChange={(e) => setPicked((p) => (e.target.checked ? [...p, t] : p.filter((x) => x !== t)))}
                />
                {t}
              </label>
            ))}
          </div>
        </fieldset>
        <Button type="submit" loading={busy} className="sm:col-span-2 sm:justify-self-start">Add source</Button>
      </form>
    </Card>
  );
}
