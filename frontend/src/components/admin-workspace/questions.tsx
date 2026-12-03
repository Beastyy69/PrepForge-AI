"use client";

import { BookCopy, CheckCircle2, Copy, Eye, ImagePlus, MoreHorizontal, Pencil, Plus, RotateCcw, Send, Trash2, X } from "lucide-react";
import { useSearchParams } from "next/navigation";
import { useEffect, useRef, useState } from "react";
import {
  Badge,
  Button,
  Card,
  Checkbox,
  ConfirmDialog,
  Drawer,
  EmptyState,
  Field,
  Input,
  Menu,
  PageHeader,
  Pagination,
  SearchInput,
  SegmentedControl,
  Select,
  Table,
  Td,
  Textarea,
  Tr,
  useToast,
} from "@/components/ui";
import { CHAPTERS, DIFFICULTIES, EXAMS, type PublishStatus, QUESTION_TYPES, type QuestionType, SUBJECTS } from "@/lib/mock/catalog";
import { answerLabel, type Question, QUESTIONS } from "@/lib/mock/questions";
import { cn } from "@/lib/utils";
import { AdminGate, BulkBar, downloadCsv, FilterSelect, fmtDate, SortHeader, StatusBadge, useCan, useTable } from "./common";

const STATUSES: PublishStatus[] = ["Draft", "In review", "Published", "Archived"];

type Draft = Question & { images: { name: string; url: string }[] };

function blank(): Draft {
  return {
    id: `Q-${String(2000 + Math.floor(Date.now() / 1000) % 7000).padStart(5, "0")}`,
    exam: "JEE Main",
    subject: "Physics",
    chapter: CHAPTERS.find((c) => c.subject === "Physics")?.name ?? "",
    topic: CHAPTERS.find((c) => c.subject === "Physics")?.topics[0] ?? "",
    difficulty: "Medium",
    type: "MCQ",
    text: "",
    options: ["", "", "", ""],
    answer: 0,
    explanation: "",
    marks: 4,
    negative: 1,
    tags: [],
    status: "Draft",
    source: "Original practice",
    attempts: 0,
    accuracy: 0,
    avgTimeSec: 0,
    author: "You",
    updatedAt: "2026-12-04",
    images: [],
  };
}

export function QuestionsAdmin() {
  return (
    <AdminGate permission="content.edit">
      <QuestionsInner />
    </AdminGate>
  );
}

function QuestionsInner() {
  const params = useSearchParams();
  const toast = useToast();
  const canPublish = useCan("content.publish");
  const [rows, setRows] = useState<Question[]>(QUESTIONS);
  const [editing, setEditing] = useState<Draft | null>(null);
  const [deleting, setDeleting] = useState<string[] | null>(null);
  const t = useTable(rows, { search: (q) => `${q.id} ${q.text} ${q.topic} ${q.chapter} ${q.tags.join(" ")}`, pageSize: 12, initialSort: { key: "updatedAt", dir: "desc" } });

  useEffect(() => {
    const q = params.get("q");
    if (!q) return;
    const hit = QUESTIONS.find((x) => x.id === q);
    t.setQuery(q);
    // eslint-disable-next-line react-hooks/set-state-in-effect -- open the question from a search deep link
    if (hit) setEditing({ ...hit, images: [] });
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [params]);

  function setStatus(ids: string[], status: PublishStatus) {
    setRows((all) => all.map((q) => (ids.includes(q.id) ? { ...q, status, updatedAt: "2026-12-04" } : q)));
    toast({ title: `${ids.length === 1 ? ids[0] : `${ids.length} questions`} → ${status}` });
  }

  function save(d: Draft, status?: PublishStatus) {
    const { images: _images, ...q } = d;
    void _images;
    const next: Question = { ...q, status: status ?? q.status, updatedAt: "2026-12-04" };
    setRows((all) => (all.some((x) => x.id === next.id) ? all.map((x) => (x.id === next.id ? next : x)) : [next, ...all]));
    toast({ title: rows.some((x) => x.id === next.id) ? "Question saved" : "Question created", description: `${next.id} · ${next.status}` });
    setEditing(null);
  }

  const sel = [...t.selected];
  const counts = Object.fromEntries(STATUSES.map((s) => [s, rows.filter((q) => q.status === s).length]));

  return (
    <>
      <PageHeader
        eyebrow="Learning content"
        title="Question bank"
        description="Author, review and publish questions. Every question maps to an exam, chapter and topic."
        actions={
          <>
            <Button
              variant="secondary"
              onClick={() => {
                downloadCsv("question-bank.csv", t.filtered.map(({ id, exam, subject, chapter, topic, type, difficulty, status, marks, negative, accuracy }) => ({ id, exam, subject, chapter, topic, type, difficulty, status, marks, negative, accuracy })));
                toast({ title: "Export ready", description: `${t.filtered.length} questions` });
              }}
            >
              Export
            </Button>
            <Button onClick={() => setEditing(blank())}>
              <Plus className="h-4 w-4" /> New question
            </Button>
          </>
        }
      />

      <div className="mb-4 grid grid-cols-2 gap-3 sm:grid-cols-4">
        {STATUSES.map((s) => (
          <button
            key={s}
            type="button"
            onClick={() => t.setFilter("status", t.filters.status === s ? "All" : s)}
            aria-pressed={t.filters.status === s}
            className={cn("rounded-xl border bg-surface p-3 text-left transition-colors hover:border-primary/40", t.filters.status === s ? "border-primary ring-2 ring-primary/15" : "border-border")}
          >
            <StatusBadge status={s} />
            <p className="mt-2 text-xl font-semibold tnum">{counts[s]}</p>
          </button>
        ))}
      </div>

      <Card className="p-0">
        <div className="flex flex-col gap-3 border-b border-border p-4 xl:flex-row xl:items-center">
          <SearchInput value={t.query} onChange={t.setQuery} placeholder="Search text, ID, topic or tag" className="xl:w-80" />
          <div className="grid grid-cols-2 gap-2 sm:flex sm:flex-wrap">
            <FilterSelect label="Exam" value={t.filters.exam} onChange={(v) => t.setFilter("exam", v)} options={["All", ...new Set(QUESTIONS.map((q) => q.exam))]} />
            <FilterSelect label="Subject" value={t.filters.subject} onChange={(v) => t.setFilter("subject", v)} options={["All", ...new Set(QUESTIONS.map((q) => q.subject))]} />
            <FilterSelect label="Type" value={t.filters.type} onChange={(v) => t.setFilter("type", v)} options={["All", ...QUESTION_TYPES]} />
            <FilterSelect label="Difficulty" value={t.filters.difficulty} onChange={(v) => t.setFilter("difficulty", v)} options={["All", ...DIFFICULTIES]} />
            <FilterSelect label="Status" value={t.filters.status} onChange={(v) => t.setFilter("status", v)} options={["All", ...STATUSES]} />
          </div>
          {(t.query || Object.values(t.filters).some((v) => v && v !== "All")) && (
            <Button variant="ghost" size="sm" onClick={t.clearFilters} className="xl:ml-auto">
              <RotateCcw className="h-3.5 w-3.5" /> Reset
            </Button>
          )}
        </div>
        {t.selected.size > 0 && (
          <div className="border-b border-border p-3">
            <BulkBar count={t.selected.size} onClear={t.clearSelection}>
              <Button size="xs" variant="secondary" onClick={() => { setStatus(sel, "In review"); t.clearSelection(); }}>
                <Send className="h-3.5 w-3.5" /> Send to review
              </Button>
              <Button size="xs" variant="secondary" disabled={!canPublish} onClick={() => { setStatus(sel, "Published"); t.clearSelection(); }}>
                <CheckCircle2 className="h-3.5 w-3.5" /> Publish
              </Button>
              <Button size="xs" variant="secondary" onClick={() => { setStatus(sel, "Archived"); t.clearSelection(); }}>
                Archive
              </Button>
              <Button size="xs" variant="secondary" className="text-danger" onClick={() => setDeleting(sel)}>
                <Trash2 className="h-3.5 w-3.5" /> Delete
              </Button>
            </BulkBar>
          </div>
        )}
        {t.filtered.length === 0 ? (
          <div className="p-6">
            <EmptyState icon={BookCopy} title="No questions match" action={<Button variant="secondary" onClick={t.clearFilters}>Reset filters</Button>} />
          </div>
        ) : (
          <Table>
            <thead>
              <tr>
                <th scope="col" className="w-10 border-b border-border bg-surface-muted/60 px-4 py-2.5">
                  <Checkbox checked={t.allOnPage} indeterminate={!t.allOnPage && t.someOnPage} onChange={t.toggleAllOnPage} label="Select all on page" srOnlyLabel />
                </th>
                <SortHeader<Question> label="Question" column="id" sort={t.sort} onSort={t.toggleSort} />
                <SortHeader<Question> label="Subject" column="subject" sort={t.sort} onSort={t.toggleSort} className="hidden md:table-cell" />
                <SortHeader<Question> label="Type" column="type" sort={t.sort} onSort={t.toggleSort} className="hidden lg:table-cell" />
                <SortHeader<Question> label="Difficulty" column="difficulty" sort={t.sort} onSort={t.toggleSort} className="hidden sm:table-cell" />
                <SortHeader<Question> label="Accuracy" column="accuracy" sort={t.sort} onSort={t.toggleSort} className="hidden xl:table-cell" />
                <SortHeader<Question> label="Status" column="status" sort={t.sort} onSort={t.toggleSort} />
                <SortHeader<Question> label="Updated" column="updatedAt" sort={t.sort} onSort={t.toggleSort} className="hidden lg:table-cell" />
                <th className="border-b border-border bg-surface-muted/60 px-4 py-2.5">
                  <span className="sr-only">Actions</span>
                </th>
              </tr>
            </thead>
            <tbody>
              {t.pageRows.map((q) => (
                <Tr key={q.id} className="cursor-pointer" onClick={() => setEditing({ ...q, images: [] })}>
                  <Td onClick={(e) => e.stopPropagation()}>
                    <Checkbox checked={t.selected.has(q.id)} onChange={() => t.toggle(q.id)} label={`Select ${q.id}`} srOnlyLabel />
                  </Td>
                  <Td className="max-w-md">
                    <p className="line-clamp-2 text-sm">{q.text}</p>
                    <p className="mt-0.5 text-xs text-muted">
                      <span className="font-mono">{q.id}</span> · {q.chapter} › {q.topic}
                    </p>
                  </Td>
                  <Td className="hidden whitespace-nowrap md:table-cell">
                    {q.subject}
                    <span className="block text-xs text-muted">{q.exam}</span>
                  </Td>
                  <Td className="hidden whitespace-nowrap lg:table-cell">{q.type}</Td>
                  <Td className="hidden sm:table-cell">
                    <Badge tone={q.difficulty === "Hard" ? "danger" : q.difficulty === "Medium" ? "warning" : "success"}>{q.difficulty}</Badge>
                  </Td>
                  <Td className="hidden tnum xl:table-cell">{q.attempts ? `${q.accuracy}%` : "—"}</Td>
                  <Td>
                    <StatusBadge status={q.status} />
                  </Td>
                  <Td className="hidden whitespace-nowrap text-muted lg:table-cell">{fmtDate(q.updatedAt)}</Td>
                  <Td onClick={(e) => e.stopPropagation()} className="text-right">
                    <Menu
                      label={`Actions for ${q.id}`}
                      width="w-48"
                      trigger={(p) => (
                        <button {...p} type="button" className="grid h-8 w-8 place-items-center rounded-lg text-muted hover:bg-surface-muted">
                          <MoreHorizontal className="h-4 w-4" />
                        </button>
                      )}
                      items={[
                        { label: "Edit", icon: Pencil, onSelect: () => setEditing({ ...q, images: [] }) },
                        {
                          label: "Duplicate",
                          icon: Copy,
                          onSelect: () => setEditing({ ...q, id: blank().id, status: "Draft", attempts: 0, accuracy: 0, images: [] }),
                        },
                        { separator: true },
                        { label: "Send to review", icon: Send, disabled: q.status === "In review", onSelect: () => setStatus([q.id], "In review") },
                        { label: "Publish", icon: CheckCircle2, disabled: !canPublish || q.status === "Published", onSelect: () => setStatus([q.id], "Published") },
                        { label: "Archive", disabled: q.status === "Archived", onSelect: () => setStatus([q.id], "Archived") },
                        { separator: true },
                        { label: "Delete", icon: Trash2, tone: "danger", onSelect: () => setDeleting([q.id]) },
                      ]}
                    />
                  </Td>
                </Tr>
              ))}
            </tbody>
          </Table>
        )}
        <div className="border-t border-border p-4">
          <Pagination page={t.page} pageCount={t.pageCount} onChange={t.setPage} total={t.filtered.length} pageSize={t.pageSize} />
        </div>
      </Card>

      <QuestionEditor draft={editing} onClose={() => setEditing(null)} onSave={save} isNew={!!editing && !rows.some((r) => r.id === editing.id)} canPublish={canPublish} />
      <ConfirmDialog
        open={!!deleting}
        onClose={() => setDeleting(null)}
        tone="danger"
        title={`Delete ${deleting?.length === 1 ? deleting[0] : `${deleting?.length} questions`}?`}
        description="Deleted questions are removed from future tests. Past attempts keep their snapshot."
        confirmLabel="Delete"
        onConfirm={() => {
          setRows((all) => all.filter((q) => !deleting?.includes(q.id)));
          t.clearSelection();
          toast({ title: "Deleted", description: `${deleting?.length} question(s)` });
        }}
      />
    </>
  );
}

/* ------------------------------ Editor ------------------------------ */

function QuestionEditor({ draft: initial, onClose, onSave, isNew, canPublish }: { draft: Draft | null; onClose: () => void; onSave: (d: Draft, status?: PublishStatus) => void; isNew: boolean; canPublish: boolean }) {
  const [d, setD] = useState<Draft | null>(initial);
  const [prev, setPrev] = useState(initial);
  const [tab, setTab] = useState<"edit" | "preview">("edit");
  const [tag, setTag] = useState("");
  const [errors, setErrors] = useState<string[]>([]);
  const fileRef = useRef<HTMLInputElement>(null);
  if (initial !== prev) {
    setPrev(initial);
    setD(initial);
    setTab("edit");
    setErrors([]);
  }

  const set = (patch: Partial<Draft>) => setD((x) => (x ? { ...x, ...patch } : x));

  function changeType(type: QuestionType) {
    if (!d) return;
    if (type === "MCQ") set({ type, options: d.options?.length ? d.options : ["", "", "", ""], answer: 0, negative: 1 });
    else if (type === "Multi-select") set({ type, options: d.options?.length ? d.options : ["", "", "", ""], answer: [], negative: 2 });
    else if (type === "Numeric") set({ type, options: undefined, answer: 0, negative: 0 });
    else set({ type, options: undefined, answer: "", negative: 0, marks: 10 });
  }

  function validate(x: Draft) {
    const e: string[] = [];
    if (x.text.trim().length < 10) e.push("Question text must be at least 10 characters.");
    if (x.type === "MCQ" || x.type === "Multi-select") {
      if ((x.options ?? []).some((o) => !o.trim())) e.push("Fill in every option or remove empty ones.");
      if ((x.options ?? []).length < 2) e.push("Add at least two options.");
      if (x.type === "Multi-select" && (!Array.isArray(x.answer) || x.answer.length === 0)) e.push("Mark at least one correct option.");
    }
    if (x.type === "Numeric" && (typeof x.answer !== "number" || Number.isNaN(x.answer))) e.push("Enter a numeric answer.");
    if (x.type === "Descriptive" && !String(x.answer).trim()) e.push("Add a model answer outline for evaluators.");
    if (!x.explanation.trim()) e.push("Add an explanation — students see it after attempting.");
    if (x.marks <= 0) e.push("Marks must be greater than zero.");
    return e;
  }

  function submit(status?: PublishStatus) {
    if (!d) return;
    const e = validate(d);
    setErrors(e);
    if (e.length) {
      setTab("edit");
      return;
    }
    onSave(d, status);
  }

  const chapters = d ? CHAPTERS.filter((c) => c.subject === d.subject) : [];
  const topics = chapters.find((c) => c.name === d?.chapter)?.topics ?? [];

  return (
    <Drawer
      open={!!initial}
      onClose={onClose}
      width="xl"
      title={isNew ? "New question" : `Edit ${initial?.id}`}
      description={d ? <span className="inline-flex items-center gap-2">Status: <StatusBadge status={d.status} /></span> : undefined}
      footer={
        d && (
          <>
            <Button variant="secondary" onClick={onClose}>
              Cancel
            </Button>
            <Button variant="secondary" onClick={() => submit()}>
              Save {d.status === "Draft" ? "draft" : ""}
            </Button>
            {d.status !== "Published" && (
              <Button variant="secondary" onClick={() => submit("In review")}>
                <Send className="h-4 w-4" /> Submit for review
              </Button>
            )}
            <Button onClick={() => submit("Published")} disabled={!canPublish} title={canPublish ? undefined : "Your role can't publish"}>
              <CheckCircle2 className="h-4 w-4" /> {d.status === "Published" ? "Save & keep published" : "Publish"}
            </Button>
          </>
        )
      }
    >
      {d && (
        <div className="space-y-5">
          <SegmentedControl
            label="Editor mode"
            value={tab}
            onChange={setTab}
            options={[
              { value: "edit", label: "Edit" },
              { value: "preview", label: "Student preview" },
            ]}
          />
          {errors.length > 0 && (
            <div role="alert" className="rounded-xl border border-danger/30 bg-danger-soft p-3 text-sm">
              <p className="font-medium">Fix {errors.length} issue{errors.length > 1 ? "s" : ""} before saving</p>
              <ul className="mt-1 list-disc pl-5 text-muted">
                {errors.map((e) => (
                  <li key={e}>{e}</li>
                ))}
              </ul>
            </div>
          )}

          {tab === "preview" ? (
            <Preview q={d} />
          ) : (
            <>
              <fieldset className="grid gap-4 sm:grid-cols-2">
                <legend className="sr-only">Classification</legend>
                <Field label="Exam" htmlFor="q-exam">
                  <Select id="q-exam" value={d.exam} onChange={(e) => set({ exam: e.target.value })}>
                    {EXAMS.map((x) => (
                      <option key={x.id}>{x.name}</option>
                    ))}
                  </Select>
                </Field>
                <Field label="Subject" htmlFor="q-subject">
                  <Select
                    id="q-subject"
                    value={d.subject}
                    onChange={(e) => {
                      const ch = CHAPTERS.find((c) => c.subject === e.target.value);
                      set({ subject: e.target.value, chapter: ch?.name ?? "", topic: ch?.topics[0] ?? "" });
                    }}
                  >
                    {SUBJECTS.map((s) => (
                      <option key={s}>{s}</option>
                    ))}
                  </Select>
                </Field>
                <Field label="Chapter" htmlFor="q-chapter">
                  <Select id="q-chapter" value={d.chapter} onChange={(e) => set({ chapter: e.target.value, topic: CHAPTERS.find((c) => c.name === e.target.value)?.topics[0] ?? "" })}>
                    {chapters.map((c) => (
                      <option key={c.id}>{c.name}</option>
                    ))}
                    {!chapters.some((c) => c.name === d.chapter) && d.chapter && <option>{d.chapter}</option>}
                  </Select>
                </Field>
                <Field label="Topic" htmlFor="q-topic">
                  <Select id="q-topic" value={d.topic} onChange={(e) => set({ topic: e.target.value })}>
                    {topics.map((t) => (
                      <option key={t}>{t}</option>
                    ))}
                    {!topics.includes(d.topic) && d.topic && <option>{d.topic}</option>}
                  </Select>
                </Field>
              </fieldset>

              <div className="grid gap-4 sm:grid-cols-2">
                <div>
                  <p className="mb-1.5 text-sm font-medium">Question type</p>
                  <SegmentedControl label="Question type" value={d.type} onChange={changeType} options={QUESTION_TYPES.map((x) => ({ value: x, label: x === "Multi-select" ? "Multi" : x === "Descriptive" ? "Written" : x }))} />
                </div>
                <div>
                  <p className="mb-1.5 text-sm font-medium">Difficulty</p>
                  <SegmentedControl label="Difficulty" value={d.difficulty} onChange={(v) => set({ difficulty: v })} options={DIFFICULTIES.map((x) => ({ value: x, label: x }))} />
                </div>
              </div>

              <Field label="Question" htmlFor="q-text" hint="Use Unicode for symbols (², √, θ, →). LaTeX rendering is on the roadmap.">
                <Textarea id="q-text" value={d.text} onChange={(e) => set({ text: e.target.value })} rows={4} placeholder="Write the question stem…" data-autofocus />
              </Field>

              <div>
                <p className="mb-1.5 text-sm font-medium">Images</p>
                <div className="flex flex-wrap gap-2">
                  {d.images.map((img) => (
                    <div key={img.url} className="group relative h-20 w-28 overflow-hidden rounded-lg border border-border">
                      {/* eslint-disable-next-line @next/next/no-img-element -- local object URL preview */}
                      <img src={img.url} alt={img.name} className="h-full w-full object-cover" />
                      <button
                        type="button"
                        onClick={() => set({ images: d.images.filter((x) => x.url !== img.url) })}
                        className="absolute right-1 top-1 grid h-6 w-6 place-items-center rounded-full bg-black/60 text-white"
                        aria-label={`Remove ${img.name}`}
                      >
                        <X className="h-3.5 w-3.5" />
                      </button>
                    </div>
                  ))}
                  <button
                    type="button"
                    onClick={() => fileRef.current?.click()}
                    className="grid h-20 w-28 place-items-center rounded-lg border border-dashed border-border-strong text-xs text-muted hover:border-primary hover:text-primary"
                  >
                    <span className="flex flex-col items-center gap-1">
                      <ImagePlus className="h-5 w-5" /> Attach image
                    </span>
                  </button>
                  <input
                    ref={fileRef}
                    type="file"
                    accept="image/png,image/jpeg,image/svg+xml"
                    className="sr-only"
                    tabIndex={-1}
                    aria-label="Attach image"
                    onChange={(e) => {
                      const f = e.target.files?.[0];
                      if (f) set({ images: [...d.images, { name: f.name, url: URL.createObjectURL(f) }] });
                      e.target.value = "";
                    }}
                  />
                </div>
                <p className="mt-1 text-xs text-muted">PNG, JPG or SVG diagrams. Images stay in your browser in this demo.</p>
              </div>

              <AnswerEditor d={d} set={set} />

              <Field label="Explanation" htmlFor="q-expl" hint="Shown to students after they answer. Explain the reasoning, not just the result.">
                <Textarea id="q-expl" value={d.explanation} onChange={(e) => set({ explanation: e.target.value })} rows={4} />
              </Field>

              <div className="grid gap-4 sm:grid-cols-3">
                <Field label="Marks" htmlFor="q-marks">
                  <Input id="q-marks" type="number" min={0} step={0.5} value={d.marks} onChange={(e) => set({ marks: Number(e.target.value) })} />
                </Field>
                <Field label="Negative marks" htmlFor="q-neg" hint="Deducted for a wrong answer">
                  <Input id="q-neg" type="number" min={0} step={0.25} value={d.negative} onChange={(e) => set({ negative: Number(e.target.value) })} />
                </Field>
                <Field label="Source" htmlFor="q-src">
                  <Select id="q-src" value={d.source} onChange={(e) => set({ source: e.target.value as Question["source"] })}>
                    <option>Original practice</option>
                    <option>Exam-pattern based</option>
                    <option>AI-generated, reviewed</option>
                  </Select>
                </Field>
              </div>

              <div>
                <label htmlFor="q-tag" className="text-sm font-medium">
                  Tags
                </label>
                <div className="mt-1.5 flex flex-wrap items-center gap-1.5 rounded-lg border border-border bg-surface p-1.5 focus-within:border-primary focus-within:ring-2 focus-within:ring-primary/20">
                  {d.tags.map((x) => (
                    <span key={x} className="inline-flex items-center gap-1 rounded-md bg-surface-muted px-2 py-0.5 text-xs">
                      {x}
                      <button type="button" onClick={() => set({ tags: d.tags.filter((y) => y !== x) })} aria-label={`Remove tag ${x}`}>
                        <X className="h-3 w-3" />
                      </button>
                    </span>
                  ))}
                  <input
                    id="q-tag"
                    value={tag}
                    onChange={(e) => setTag(e.target.value)}
                    onKeyDown={(e) => {
                      if ((e.key === "Enter" || e.key === ",") && tag.trim()) {
                        e.preventDefault();
                        set({ tags: [...new Set([...d.tags, tag.trim()])] });
                        setTag("");
                      } else if (e.key === "Backspace" && !tag && d.tags.length) set({ tags: d.tags.slice(0, -1) });
                    }}
                    placeholder={d.tags.length ? "" : "e.g. PYQ pattern, common trap"}
                    className="min-w-32 flex-1 bg-transparent px-1 py-0.5 text-sm outline-none"
                  />
                </div>
              </div>

              {!isNew && (
                <div className="grid grid-cols-3 gap-3 rounded-xl bg-surface-muted/60 p-3 text-center text-sm">
                  <div>
                    <p className="font-semibold tnum">{d.attempts.toLocaleString("en-IN")}</p>
                    <p className="text-xs text-muted">Attempts</p>
                  </div>
                  <div>
                    <p className="font-semibold tnum">{d.attempts ? `${d.accuracy}%` : "—"}</p>
                    <p className="text-xs text-muted">Accuracy</p>
                  </div>
                  <div>
                    <p className="font-semibold tnum">{d.avgTimeSec ? `${d.avgTimeSec}s` : "—"}</p>
                    <p className="text-xs text-muted">Avg. time</p>
                  </div>
                </div>
              )}
            </>
          )}
        </div>
      )}
    </Drawer>
  );
}

function AnswerEditor({ d, set }: { d: Draft; set: (p: Partial<Draft>) => void }) {
  if (d.type === "Numeric")
    return (
      <Field label="Correct numeric answer" htmlFor="q-num" hint="Students' answers are accepted within ±0.01.">
        <Input id="q-num" type="number" step="any" value={typeof d.answer === "number" ? d.answer : 0} onChange={(e) => set({ answer: e.target.valueAsNumber })} className="sm:w-48" />
      </Field>
    );
  if (d.type === "Descriptive")
    return (
      <Field label="Model answer outline" htmlFor="q-model" hint="Evaluators and the AI grader use this rubric.">
        <Textarea id="q-model" value={String(d.answer)} onChange={(e) => set({ answer: e.target.value })} rows={4} placeholder="Key points, expected structure, marking scheme…" />
      </Field>
    );

  const options = d.options ?? [];
  const multi = d.type === "Multi-select";
  const correct = (i: number) => (multi ? Array.isArray(d.answer) && d.answer.includes(i) : d.answer === i);
  const toggle = (i: number) => {
    if (!multi) return set({ answer: i });
    const cur = Array.isArray(d.answer) ? d.answer : [];
    set({ answer: cur.includes(i) ? cur.filter((x) => x !== i) : [...cur, i].sort() });
  };

  return (
    <fieldset>
      <legend className="mb-1.5 text-sm font-medium">
        Options <span className="font-normal text-muted">— {multi ? "tick every correct option" : "select the correct option"}</span>
      </legend>
      <div className="space-y-2">
        {options.map((o, i) => (
          <div key={i} className={cn("flex items-center gap-2 rounded-lg border p-1.5 pl-2.5", correct(i) ? "border-success/50 bg-success-soft" : "border-border")}>
            <input
              type={multi ? "checkbox" : "radio"}
              name="correct-option"
              checked={correct(i)}
              onChange={() => toggle(i)}
              aria-label={`Mark option ${String.fromCharCode(65 + i)} correct`}
              className="h-4 w-4 accent-[var(--success)]"
            />
            <span className="w-5 text-sm font-semibold text-muted">{String.fromCharCode(65 + i)}</span>
            <input
              value={o}
              onChange={(e) => set({ options: options.map((x, j) => (j === i ? e.target.value : x)) })}
              placeholder={`Option ${String.fromCharCode(65 + i)}`}
              aria-label={`Option ${String.fromCharCode(65 + i)} text`}
              className="h-8 min-w-0 flex-1 bg-transparent text-sm outline-none"
            />
            <button
              type="button"
              disabled={options.length <= 2}
              onClick={() => {
                const next = options.filter((_, j) => j !== i);
                const ans = multi ? (Array.isArray(d.answer) ? d.answer.filter((x) => x !== i).map((x) => (x > i ? x - 1 : x)) : []) : typeof d.answer === "number" ? (d.answer === i ? 0 : d.answer > i ? d.answer - 1 : d.answer) : 0;
                set({ options: next, answer: ans });
              }}
              className="grid h-7 w-7 place-items-center rounded-md text-muted hover:bg-surface-muted hover:text-danger disabled:opacity-30"
              aria-label={`Remove option ${String.fromCharCode(65 + i)}`}
            >
              <Trash2 className="h-3.5 w-3.5" />
            </button>
          </div>
        ))}
      </div>
      {options.length < 6 && (
        <Button size="xs" variant="ghost" className="mt-2" onClick={() => set({ options: [...options, ""] })}>
          <Plus className="h-3.5 w-3.5" /> Add option
        </Button>
      )}
    </fieldset>
  );
}

function Preview({ q }: { q: Draft }) {
  return (
    <div className="rounded-2xl border border-border bg-surface p-5">
      <div className="mb-3 flex flex-wrap items-center gap-2 text-xs text-muted">
        <Eye className="h-3.5 w-3.5" /> As students see it
        <Badge>{q.type}</Badge>
        <Badge>{q.difficulty}</Badge>
        <span className="ml-auto tnum">
          +{q.marks} / −{q.negative}
        </span>
      </div>
      <p className="whitespace-pre-wrap text-[15px] leading-relaxed">{q.text || <span className="text-muted">Question text will appear here.</span>}</p>
      {q.images.map((img) => (
        // eslint-disable-next-line @next/next/no-img-element -- local object URL preview
        <img key={img.url} src={img.url} alt={img.name} className="mt-3 max-h-56 rounded-lg border border-border" />
      ))}
      {q.options && (
        <ol className="mt-4 space-y-2">
          {q.options.map((o, i) => (
            <li key={i} className="flex gap-3 rounded-xl border border-border px-3 py-2.5 text-sm">
              <span className="font-semibold text-muted">{String.fromCharCode(65 + i)}</span>
              {o || <span className="text-muted">Empty option</span>}
            </li>
          ))}
        </ol>
      )}
      {q.type === "Numeric" && <div className="mt-4 h-10 w-48 rounded-lg border border-border bg-surface-muted/50 px-3 py-2 text-sm text-muted">Enter a number</div>}
      {q.type === "Descriptive" && <div className="mt-4 h-24 rounded-lg border border-border bg-surface-muted/50 p-3 text-sm text-muted">Students write their answer here</div>}
      <div className="mt-5 rounded-xl bg-success-soft p-3 text-sm">
        <p className="font-medium">Answer: {q.text ? answerLabel(q) : "—"}</p>
        <p className="mt-1 text-muted">{q.explanation || "Explanation will appear here."}</p>
      </div>
    </div>
  );
}
