"use client";

import { Archive, CalendarClock, CheckCircle2, Copy, FileStack, FileText, Flag, MoreHorizontal, Pencil, Plus, Send, Timer, Trash2, Undo2, Video } from "lucide-react";
import { useState } from "react";
import {
  Badge,
  Button,
  Card,
  ConfirmDialog,
  Dialog,
  EmptyState,
  Field,
  Input,
  Menu,
  PageHeader,
  SearchInput,
  Select,
  Table,
  Tabs,
  Td,
  Textarea,
  Th,
  Tr,
  useToast,
} from "@/components/ui";
import { ADMIN_MOCK_TESTS, CONTENT, type ContentItem, type MockTestAdmin } from "@/lib/mock/admin";
import { EXAMS } from "@/lib/mock/catalog";
import { cn } from "@/lib/utils";
import { AdminGate, FilterSelect, fmtDate, StatusBadge, useCan } from "./common";

/* ------------------------------ Mock tests ------------------------------ */

const TEST_STATUSES: MockTestAdmin["status"][] = ["Draft", "Scheduled", "Live", "Closed"];

export function MockTestsAdmin() {
  return (
    <AdminGate permission="tests.manage">
      <MockTestsInner />
    </AdminGate>
  );
}

type TestDraft = MockTestAdmin & { start: string; end: string; shuffle: boolean; instructions: string };

function MockTestsInner() {
  const toast = useToast();
  const [tests, setTests] = useState<MockTestAdmin[]>(ADMIN_MOCK_TESTS);
  const [status, setStatus] = useState<"All" | MockTestAdmin["status"]>("All");
  const [query, setQuery] = useState("");
  const [editing, setEditing] = useState<TestDraft | null>(null);
  const [deleting, setDeleting] = useState<MockTestAdmin | null>(null);
  const list = tests.filter((t) => (status === "All" || t.status === status) && `${t.name} ${t.exam}`.toLowerCase().includes(query.toLowerCase()));

  function patch(id: string, p: Partial<MockTestAdmin>, msg: string) {
    setTests((all) => all.map((t) => (t.id === id ? { ...t, ...p } : t)));
    toast({ title: msg });
  }

  function save(d: TestDraft) {
    const { start, end, shuffle: _s, instructions: _i, ...t } = d;
    void _s;
    void _i;
    const window = start && end ? `${fmtDate(start.slice(0, 10))} – ${fmtDate(end.slice(0, 10))}` : t.window;
    const next = { ...t, window, status: t.status === "Draft" && start ? ("Scheduled" as const) : t.status };
    const exists = tests.some((x) => x.id === t.id);
    setTests((all) => (exists ? all.map((x) => (x.id === t.id ? next : x)) : [next, ...all]));
    toast({ title: exists ? "Mock test updated" : "Mock test created", description: `${next.name} · ${next.status}` });
    setEditing(null);
  }

  const toDraft = (t: MockTestAdmin): TestDraft => ({ ...t, start: "", end: "", shuffle: true, instructions: "Each correct answer earns full marks. Unanswered questions score zero." });

  return (
    <>
      <PageHeader
        eyebrow="Learning content"
        title="Mock tests"
        description="Build full-length and sectional tests, set the marking scheme and schedule the attempt window."
        actions={
          <Button
            onClick={() =>
              setEditing(
                toDraft({ id: `mt-${Date.now()}`, name: "", exam: "JEE Main", sections: ["Physics", "Chemistry", "Mathematics"], questions: 75, durationMin: 180, marks: 300, negative: "−1 (MCQ)", status: "Draft", window: "Not scheduled", attempts: 0, avgScore: 0 }),
              )
            }
          >
            <Plus className="h-4 w-4" /> New mock test
          </Button>
        }
      />
      <div className="mb-4 flex flex-col gap-3 sm:flex-row sm:items-center">
        <Tabs
          label="Filter by status"
          variant="pill"
          value={status}
          onChange={setStatus}
          items={[{ value: "All" as const, label: "All", count: tests.length }, ...TEST_STATUSES.map((s) => ({ value: s, label: s, count: tests.filter((t) => t.status === s).length }))]}
        />
        <SearchInput value={query} onChange={setQuery} placeholder="Search tests" className="sm:ml-auto sm:w-64" />
      </div>
      {list.length === 0 ? (
        <EmptyState icon={Timer} title="No mock tests here" />
      ) : (
        <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-3">
          {list.map((t) => (
            <Card key={t.id} className="flex flex-col">
              <div className="flex items-start justify-between gap-3">
                <div className="min-w-0">
                  <StatusBadge status={t.status} />
                  <h3 className="mt-2 font-semibold leading-snug">{t.name}</h3>
                  <p className="text-sm text-muted">{t.exam}</p>
                </div>
                <Menu
                  label={`Actions for ${t.name}`}
                  width="w-48"
                  trigger={(p) => (
                    <button {...p} type="button" className="grid h-8 w-8 shrink-0 place-items-center rounded-lg text-muted hover:bg-surface-muted">
                      <MoreHorizontal className="h-4 w-4" />
                    </button>
                  )}
                  items={[
                    { label: "Edit", icon: Pencil, onSelect: () => setEditing(toDraft(t)) },
                    { label: "Duplicate", icon: Copy, onSelect: () => setEditing(toDraft({ ...t, id: `mt-${Date.now()}`, name: `${t.name} (copy)`, status: "Draft", window: "Not scheduled", attempts: 0, avgScore: 0 })) },
                    { separator: true },
                    t.status === "Live"
                      ? { label: "Close now", icon: Archive, onSelect: () => patch(t.id, { status: "Closed" }, `${t.name} closed`) }
                      : t.status === "Closed"
                        ? { label: "Reopen", icon: Undo2, onSelect: () => patch(t.id, { status: "Live" }, `${t.name} reopened`) }
                        : { label: "Go live now", icon: Send, onSelect: () => patch(t.id, { status: "Live", window: "Open now" }, `${t.name} is live`) },
                    { separator: true },
                    { label: "Delete", icon: Trash2, tone: "danger", disabled: t.attempts > 0, onSelect: () => setDeleting(t) },
                  ]}
                />
              </div>
              <dl className="mt-4 grid grid-cols-3 gap-2 text-center text-sm">
                <div className="rounded-lg bg-surface-muted/70 p-2">
                  <dt className="text-[11px] text-muted">Questions</dt>
                  <dd className="font-semibold tnum">{t.questions}</dd>
                </div>
                <div className="rounded-lg bg-surface-muted/70 p-2">
                  <dt className="text-[11px] text-muted">Duration</dt>
                  <dd className="font-semibold tnum">{t.durationMin}m</dd>
                </div>
                <div className="rounded-lg bg-surface-muted/70 p-2">
                  <dt className="text-[11px] text-muted">Marks</dt>
                  <dd className="font-semibold tnum">{t.marks}</dd>
                </div>
              </dl>
              <div className="mt-3 flex flex-wrap gap-1">
                {t.sections.map((s) => (
                  <Badge key={s}>{s}</Badge>
                ))}
              </div>
              <div className="mt-auto space-y-1.5 pt-4 text-sm">
                <p className="flex items-center gap-2 text-muted">
                  <CalendarClock className="h-4 w-4" /> {t.window}
                </p>
                <p className="flex items-center justify-between text-muted">
                  <span>Negative: {t.negative}</span>
                  {t.attempts > 0 && (
                    <span className="tnum">
                      {t.attempts.toLocaleString("en-IN")} attempts · avg {t.avgScore}/{t.marks}
                    </span>
                  )}
                </p>
              </div>
            </Card>
          ))}
        </div>
      )}
      <TestDialog draft={editing} onClose={() => setEditing(null)} onSave={save} isNew={!!editing && !tests.some((t) => t.id === editing.id)} />
      <ConfirmDialog
        open={!!deleting}
        onClose={() => setDeleting(null)}
        tone="danger"
        title={`Delete ${deleting?.name}?`}
        description="This test has no attempts, so it can be removed permanently."
        confirmLabel="Delete test"
        onConfirm={() => {
          setTests((all) => all.filter((t) => t.id !== deleting?.id));
          toast({ title: "Mock test deleted" });
        }}
      />
    </>
  );
}

function TestDialog({ draft, onClose, onSave, isNew }: { draft: TestDraft | null; onClose: () => void; onSave: (d: TestDraft) => void; isNew: boolean }) {
  const [d, setD] = useState(draft);
  const [prev, setPrev] = useState(draft);
  const [error, setError] = useState<string | null>(null);
  if (draft !== prev) {
    setPrev(draft);
    setD(draft);
    setError(null);
  }
  const set = (p: Partial<TestDraft>) => setD((x) => (x ? { ...x, ...p } : x));
  const examSubjects = EXAMS.find((e) => e.name === d?.exam || e.short === d?.exam)?.subjects ?? d?.sections ?? [];

  function submit() {
    if (!d) return;
    if (!d.name.trim()) return setError("Give the test a name.");
    if (!d.sections.length) return setError("Pick at least one section.");
    if (d.start && d.end && d.end <= d.start) return setError("The window must end after it starts.");
    onSave(d);
  }

  return (
    <Dialog
      open={!!draft}
      onClose={onClose}
      size="lg"
      title={isNew ? "New mock test" : `Edit ${draft?.name}`}
      footer={
        <>
          <Button variant="secondary" onClick={onClose}>
            Cancel
          </Button>
          <Button onClick={submit}>{isNew ? "Create test" : "Save changes"}</Button>
        </>
      }
    >
      {d && (
        <div className="grid gap-4 sm:grid-cols-2">
          <div className="sm:col-span-2">
            <Field label="Test name" htmlFor="mt-name">
              <Input id="mt-name" value={d.name} onChange={(e) => set({ name: e.target.value })} placeholder="e.g. JEE Main Full Mock 09" data-autofocus />
            </Field>
          </div>
          <Field label="Exam" htmlFor="mt-exam">
            <Select
              id="mt-exam"
              value={d.exam}
              onChange={(e) => {
                const ex = EXAMS.find((x) => x.name === e.target.value);
                set({ exam: e.target.value, sections: ex?.subjects ?? [], durationMin: ex?.durationMin ?? d.durationMin, marks: ex?.totalMarks ?? d.marks });
              }}
            >
              {EXAMS.map((x) => (
                <option key={x.id}>{x.name}</option>
              ))}
              {!EXAMS.some((x) => x.name === d.exam) && <option>{d.exam}</option>}
            </Select>
          </Field>
          <Field label="Negative marking" htmlFor="mt-neg">
            <Input id="mt-neg" value={d.negative} onChange={(e) => set({ negative: e.target.value })} />
          </Field>
          <fieldset className="sm:col-span-2">
            <legend className="mb-1.5 text-sm font-medium">Sections</legend>
            <div className="flex flex-wrap gap-2">
              {[...new Set([...examSubjects, ...d.sections])].map((s) => {
                const on = d.sections.includes(s);
                return (
                  <button
                    key={s}
                    type="button"
                    aria-pressed={on}
                    onClick={() => set({ sections: on ? d.sections.filter((x) => x !== s) : [...d.sections, s] })}
                    className={cn("rounded-full border px-3 py-1 text-sm", on ? "border-primary bg-primary-soft text-primary" : "border-border text-muted hover:border-primary/40")}
                  >
                    {s}
                  </button>
                );
              })}
            </div>
          </fieldset>
          <Field label="Questions" htmlFor="mt-q">
            <Input id="mt-q" type="number" min={1} value={d.questions} onChange={(e) => set({ questions: Number(e.target.value) })} />
          </Field>
          <Field label="Duration (minutes)" htmlFor="mt-dur">
            <Input id="mt-dur" type="number" min={5} value={d.durationMin} onChange={(e) => set({ durationMin: Number(e.target.value) })} />
          </Field>
          <Field label="Total marks" htmlFor="mt-marks">
            <Input id="mt-marks" type="number" min={1} value={d.marks} onChange={(e) => set({ marks: Number(e.target.value) })} />
          </Field>
          <Field label="Status" htmlFor="mt-status">
            <Select id="mt-status" value={d.status} onChange={(e) => set({ status: e.target.value as MockTestAdmin["status"] })}>
              {TEST_STATUSES.map((s) => (
                <option key={s}>{s}</option>
              ))}
            </Select>
          </Field>
          <Field label="Window opens" htmlFor="mt-start" hint="Leave empty to keep the current window">
            <Input id="mt-start" type="datetime-local" value={d.start} onChange={(e) => set({ start: e.target.value })} />
          </Field>
          <Field label="Window closes" htmlFor="mt-end">
            <Input id="mt-end" type="datetime-local" value={d.end} onChange={(e) => set({ end: e.target.value })} />
          </Field>
          <div className="sm:col-span-2">
            <Field label="Instructions shown before the test" htmlFor="mt-ins">
              <Textarea id="mt-ins" rows={3} value={d.instructions} onChange={(e) => set({ instructions: e.target.value })} />
            </Field>
          </div>
          <label className="flex items-center gap-2 text-sm sm:col-span-2">
            <input type="checkbox" checked={d.shuffle} onChange={(e) => set({ shuffle: e.target.checked })} className="h-4 w-4 accent-[var(--primary)]" />
            Shuffle question order within each section
          </label>
          {error && <p className="text-sm text-danger sm:col-span-2">{error}</p>}
        </div>
      )}
    </Dialog>
  );
}

/* ------------------------- Content / resources ------------------------- */

const WORKFLOW: ContentItem["status"][] = ["Draft", "In review", "Published", "Archived"];
const TYPE_ICON: Record<ContentItem["type"], typeof FileText> = { "Video lesson": Video, "Notes PDF": FileText, "Formula sheet": FileText, "Question set": FileStack, Article: FileText };

export function ContentAdmin() {
  return (
    <AdminGate permission="content.edit">
      <ContentInner />
    </AdminGate>
  );
}

function ContentInner() {
  const toast = useToast();
  const canPublish = useCan("content.publish");
  const [items, setItems] = useState<ContentItem[]>(CONTENT);
  const [view, setView] = useState<"board" | "table">("board");
  const [type, setType] = useState("All");
  const [query, setQuery] = useState("");
  const [creating, setCreating] = useState(false);
  const [draft, setDraft] = useState({ title: "", type: "Notes PDF" as ContentItem["type"], exam: "JEE Main", subject: "Physics" });
  const [feedback, setFeedback] = useState<ContentItem | null>(null);
  const [note, setNote] = useState("");
  const list = items.filter((i) => (type === "All" || i.type === type) && `${i.title} ${i.subject} ${i.author}`.toLowerCase().includes(query.toLowerCase()));

  function move(item: ContentItem, status: ContentItem["status"]) {
    setItems((all) => all.map((x) => (x.id === item.id ? { ...x, status, updated: "2026-12-04", flagged: status === "Published" ? undefined : x.flagged } : x)));
    toast({ title: `Moved to ${status}`, description: item.title });
  }

  function actions(i: ContentItem) {
    const next: { label: string; to: ContentItem["status"]; icon: typeof Send; disabled?: boolean }[] = [];
    if (i.status === "Draft") next.push({ label: "Submit for review", to: "In review", icon: Send });
    if (i.status === "In review") next.push({ label: "Approve & publish", to: "Published", icon: CheckCircle2, disabled: !canPublish });
    if (i.status === "Published") next.push({ label: "Archive", to: "Archived", icon: Archive });
    if (i.status === "Archived") next.push({ label: "Restore to draft", to: "Draft", icon: Undo2 });
    return next;
  }

  return (
    <>
      <PageHeader
        eyebrow="Learning content"
        title="Content & resources"
        description="Lessons, notes and question sets move through Draft → In review → Published. Archived items are hidden from students."
        actions={
          <Button onClick={() => setCreating(true)}>
            <Plus className="h-4 w-4" /> New resource
          </Button>
        }
      />
      <div className="mb-4 flex flex-col gap-2 sm:flex-row sm:items-center">
        <SearchInput value={query} onChange={setQuery} placeholder="Search title, subject, author" className="sm:w-72" />
        <FilterSelect label="Type" value={type} onChange={setType} options={["All", "Video lesson", "Notes PDF", "Formula sheet", "Question set", "Article"]} />
        <Tabs
          className="sm:ml-auto"
          label="View"
          variant="pill"
          value={view}
          onChange={setView}
          items={[
            { value: "board", label: "Board" },
            { value: "table", label: "Table" },
          ]}
        />
      </div>

      {view === "board" ? (
        <div className="grid gap-4 md:grid-cols-2 xl:grid-cols-4">
          {WORKFLOW.map((col) => {
            const colItems = list.filter((i) => i.status === col);
            return (
              <section key={col} aria-label={col} className="rounded-2xl border border-border bg-surface-muted/40 p-3">
                <header className="mb-3 flex items-center justify-between px-1">
                  <StatusBadge status={col} />
                  <span className="text-xs text-muted tnum">{colItems.length}</span>
                </header>
                <div className="space-y-2.5">
                  {colItems.map((i) => {
                    const Icon = TYPE_ICON[i.type];
                    return (
                      <article key={i.id} className="rounded-xl border border-border bg-surface p-3 shadow-card">
                        <p className="flex items-center gap-1.5 text-[11px] font-medium uppercase tracking-wide text-muted">
                          <Icon className="h-3.5 w-3.5" /> {i.type}
                        </p>
                        <h3 className="mt-1.5 text-sm font-medium leading-snug">{i.title}</h3>
                        <p className="mt-1 text-xs text-muted">
                          {i.exam} · {i.subject} · {i.author}
                        </p>
                        {i.flagged && (
                          <p className="mt-2 flex items-start gap-1.5 rounded-lg bg-warning-soft px-2 py-1.5 text-xs">
                            <Flag className="mt-0.5 h-3 w-3 shrink-0 text-warning" /> {i.flagged}
                          </p>
                        )}
                        <div className="mt-3 flex flex-wrap items-center gap-1.5">
                          {actions(i).map((a) => (
                            <Button key={a.label} size="xs" variant={a.to === "Published" ? "primary" : "secondary"} disabled={a.disabled} onClick={() => move(i, a.to)}>
                              <a.icon className="h-3.5 w-3.5" /> {a.label}
                            </Button>
                          ))}
                          {i.status === "In review" && (
                            <Button size="xs" variant="ghost" onClick={() => { setFeedback(i); setNote(""); }}>
                              Request changes
                            </Button>
                          )}
                          <span className="ml-auto text-[11px] text-muted">{i.status === "Published" ? `${i.views.toLocaleString("en-IN")} views` : fmtDate(i.updated)}</span>
                        </div>
                      </article>
                    );
                  })}
                  {!colItems.length && <p className="rounded-xl border border-dashed border-border px-3 py-6 text-center text-xs text-muted">Nothing here</p>}
                </div>
              </section>
            );
          })}
        </div>
      ) : (
        <Card className="p-0">
          <Table>
            <thead>
              <tr>
                <Th>Title</Th>
                <Th className="hidden md:table-cell">Type</Th>
                <Th className="hidden lg:table-cell">Exam · Subject</Th>
                <Th className="hidden lg:table-cell">Author</Th>
                <Th>Status</Th>
                <Th className="hidden sm:table-cell">Updated</Th>
                <Th>
                  <span className="sr-only">Actions</span>
                </Th>
              </tr>
            </thead>
            <tbody>
              {list.map((i) => (
                <Tr key={i.id}>
                  <Td className="max-w-sm">
                    <p className="font-medium">{i.title}</p>
                    {i.flagged && <p className="text-xs text-warning">{i.flagged}</p>}
                  </Td>
                  <Td className="hidden whitespace-nowrap md:table-cell">{i.type}</Td>
                  <Td className="hidden whitespace-nowrap lg:table-cell">
                    {i.exam} · {i.subject}
                  </Td>
                  <Td className="hidden whitespace-nowrap lg:table-cell">{i.author}</Td>
                  <Td>
                    <StatusBadge status={i.status} />
                  </Td>
                  <Td className="hidden whitespace-nowrap text-muted sm:table-cell">{fmtDate(i.updated)}</Td>
                  <Td className="text-right">
                    <Menu
                      label={`Actions for ${i.title}`}
                      width="w-52"
                      trigger={(p) => (
                        <button {...p} type="button" className="grid h-8 w-8 place-items-center rounded-lg text-muted hover:bg-surface-muted">
                          <MoreHorizontal className="h-4 w-4" />
                        </button>
                      )}
                      items={[
                        ...actions(i).map((a) => ({ label: a.label, icon: a.icon, disabled: a.disabled, onSelect: () => move(i, a.to) })),
                        ...(i.status === "In review" ? [{ label: "Request changes", onSelect: () => { setFeedback(i); setNote(""); } }] : []),
                      ]}
                    />
                  </Td>
                </Tr>
              ))}
            </tbody>
          </Table>
          {!list.length && (
            <div className="p-6">
              <EmptyState icon={FileStack} title="No resources match" />
            </div>
          )}
        </Card>
      )}

      <Dialog
        open={creating}
        onClose={() => setCreating(false)}
        title="New resource"
        description="Resources start as drafts. Submit for review when ready."
        footer={
          <>
            <Button variant="secondary" onClick={() => setCreating(false)}>
              Cancel
            </Button>
            <Button
              disabled={!draft.title.trim()}
              onClick={() => {
                setItems((all) => [{ id: `ct-${Date.now()}`, title: draft.title.trim(), type: draft.type, exam: draft.exam, subject: draft.subject, author: "You", status: "Draft", updated: "2026-12-04", views: 0 }, ...all]);
                toast({ title: "Draft created", description: draft.title });
                setCreating(false);
                setDraft({ ...draft, title: "" });
              }}
            >
              Create draft
            </Button>
          </>
        }
      >
        <div className="grid gap-4 sm:grid-cols-2">
          <div className="sm:col-span-2">
            <Field label="Title" htmlFor="ct-title">
              <Input id="ct-title" value={draft.title} onChange={(e) => setDraft({ ...draft, title: e.target.value })} data-autofocus />
            </Field>
          </div>
          <Field label="Type" htmlFor="ct-type">
            <Select id="ct-type" value={draft.type} onChange={(e) => setDraft({ ...draft, type: e.target.value as ContentItem["type"] })}>
              {Object.keys(TYPE_ICON).map((t) => (
                <option key={t}>{t}</option>
              ))}
            </Select>
          </Field>
          <Field label="Exam" htmlFor="ct-exam">
            <Select id="ct-exam" value={draft.exam} onChange={(e) => setDraft({ ...draft, exam: e.target.value, subject: EXAMS.find((x) => x.name === e.target.value)?.subjects[0] ?? "" })}>
              {EXAMS.map((x) => (
                <option key={x.id}>{x.name}</option>
              ))}
            </Select>
          </Field>
          <div className="sm:col-span-2">
            <Field label="Subject" htmlFor="ct-subject">
              <Select id="ct-subject" value={draft.subject} onChange={(e) => setDraft({ ...draft, subject: e.target.value })}>
                {(EXAMS.find((x) => x.name === draft.exam)?.subjects ?? []).map((s) => (
                  <option key={s}>{s}</option>
                ))}
              </Select>
            </Field>
          </div>
        </div>
      </Dialog>

      <Dialog
        open={!!feedback}
        onClose={() => setFeedback(null)}
        title="Request changes"
        description={feedback?.title}
        footer={
          <>
            <Button variant="secondary" onClick={() => setFeedback(null)}>
              Cancel
            </Button>
            <Button
              disabled={!note.trim()}
              onClick={() => {
                if (!feedback) return;
                setItems((all) => all.map((x) => (x.id === feedback.id ? { ...x, status: "Draft", flagged: `Changes requested: ${note.trim()}` } : x)));
                toast({ title: "Sent back to author", description: feedback.author });
                setFeedback(null);
              }}
            >
              Send back to draft
            </Button>
          </>
        }
      >
        <Field label="What needs to change?" htmlFor="ct-note">
          <Textarea id="ct-note" rows={4} value={note} onChange={(e) => setNote(e.target.value)} placeholder="e.g. Q14's answer key should be (c); add a diagram for Q22." data-autofocus />
        </Field>
      </Dialog>
    </>
  );
}
