"use client";

import { ChevronRight, FolderTree, GraduationCap, MoreHorizontal, Pencil, Plus, Trash2, X } from "lucide-react";
import { useState } from "react";
import { Badge, Button, Card, ConfirmDialog, Dialog, EmptyState, Field, Input, Menu, PageHeader, SearchInput, Select, Table, Td, Th, Tr, useToast } from "@/components/ui";
import { CHAPTERS, type Chapter, EXAMS, type Exam, type PublishStatus } from "@/lib/mock/catalog";
import { QUESTIONS } from "@/lib/mock/questions";
import { cn } from "@/lib/utils";
import { AdminGate, FilterSelect, fmtDate, StatusBadge, useCan } from "./common";

const CATEGORIES: Exam["category"][] = ["Engineering", "Medical", "Management", "Civil Services", "Postgraduate", "Placement"];
const STATUSES: PublishStatus[] = ["Draft", "In review", "Published", "Archived"];

/* --------------------------------- Exams --------------------------------- */

export function ExamsAdmin() {
  return (
    <AdminGate permission="content.edit">
      <ExamsInner />
    </AdminGate>
  );
}

function ExamsInner() {
  const toast = useToast();
  const canPublish = useCan("content.publish");
  const [exams, setExams] = useState<Exam[]>(EXAMS);
  const [query, setQuery] = useState("");
  const [category, setCategory] = useState("All");
  const [editing, setEditing] = useState<Exam | null>(null);
  const [deleting, setDeleting] = useState<Exam | null>(null);
  const list = exams.filter((e) => (category === "All" || e.category === category) && `${e.name} ${e.short}`.toLowerCase().includes(query.toLowerCase()));

  function save(e: Exam) {
    setExams((all) => (all.some((x) => x.id === e.id) ? all.map((x) => (x.id === e.id ? e : x)) : [e, ...all]));
    toast({ title: exams.some((x) => x.id === e.id) ? "Exam updated" : "Exam created", description: e.name });
    setEditing(null);
  }

  return (
    <>
      <PageHeader
        eyebrow="Learning content"
        title="Exams & courses"
        description="Each exam defines its subjects, pattern and marking scheme. Students pick one as their target."
        actions={
          <Button
            onClick={() =>
              setEditing({ id: `exam-${Date.now()}`, name: "", short: "", category: "Engineering", subjects: [], durationMin: 180, totalMarks: 300, students: 0, status: "Draft", nextExamDate: "2027-06-01" })
            }
          >
            <Plus className="h-4 w-4" /> New exam
          </Button>
        }
      />
      <div className="mb-4 flex flex-col gap-2 sm:flex-row">
        <SearchInput value={query} onChange={setQuery} placeholder="Search exams" className="sm:w-72" />
        <FilterSelect label="Category" value={category} onChange={setCategory} options={["All", ...CATEGORIES]} />
      </div>
      {list.length === 0 ? (
        <EmptyState icon={GraduationCap} title="No exams match" />
      ) : (
        <Card className="p-0">
          <Table>
            <thead>
              <tr>
                <Th>Exam</Th>
                <Th>Category</Th>
                <Th className="hidden md:table-cell">Subjects</Th>
                <Th className="hidden lg:table-cell">Pattern</Th>
                <Th>Students</Th>
                <Th>Status</Th>
                <Th className="hidden lg:table-cell">Next exam</Th>
                <Th>
                  <span className="sr-only">Actions</span>
                </Th>
              </tr>
            </thead>
            <tbody>
              {list.map((e) => (
                <Tr key={e.id}>
                  <Td>
                    <p className="font-medium">{e.name}</p>
                    <p className="text-xs text-muted">{e.short}</p>
                  </Td>
                  <Td className="whitespace-nowrap">{e.category}</Td>
                  <Td className="hidden md:table-cell">
                    <div className="flex max-w-xs flex-wrap gap-1">
                      {e.subjects.map((s) => (
                        <Badge key={s}>{s}</Badge>
                      ))}
                    </div>
                  </Td>
                  <Td className="hidden whitespace-nowrap text-muted lg:table-cell tnum">
                    {e.durationMin} min · {e.totalMarks} marks
                  </Td>
                  <Td className="tnum">{e.students.toLocaleString("en-IN")}</Td>
                  <Td>
                    <StatusBadge status={e.status} />
                  </Td>
                  <Td className="hidden whitespace-nowrap text-muted lg:table-cell">{fmtDate(e.nextExamDate)}</Td>
                  <Td className="text-right">
                    <Menu
                      label={`Actions for ${e.name}`}
                      width="w-44"
                      trigger={(p) => (
                        <button {...p} type="button" className="grid h-8 w-8 place-items-center rounded-lg text-muted hover:bg-surface-muted">
                          <MoreHorizontal className="h-4 w-4" />
                        </button>
                      )}
                      items={[
                        { label: "Edit", icon: Pencil, onSelect: () => setEditing(e) },
                        {
                          label: e.status === "Published" ? "Archive" : "Publish",
                          disabled: !canPublish,
                          onSelect: () => {
                            const status: PublishStatus = e.status === "Published" ? "Archived" : "Published";
                            setExams((all) => all.map((x) => (x.id === e.id ? { ...x, status } : x)));
                            toast({ title: `${e.name} ${status.toLowerCase()}` });
                          },
                        },
                        { separator: true },
                        { label: "Delete", icon: Trash2, tone: "danger", onSelect: () => setDeleting(e) },
                      ]}
                    />
                  </Td>
                </Tr>
              ))}
            </tbody>
          </Table>
        </Card>
      )}
      <ExamDialog exam={editing} onClose={() => setEditing(null)} onSave={save} isNew={!!editing && !exams.some((x) => x.id === editing.id)} />
      <ConfirmDialog
        open={!!deleting}
        onClose={() => setDeleting(null)}
        tone="danger"
        title={`Delete ${deleting?.name}?`}
        description={deleting?.students ? `${deleting.students.toLocaleString("en-IN")} students target this exam. Consider archiving instead.` : "This exam has no students yet."}
        confirmLabel="Delete exam"
        onConfirm={() => {
          setExams((all) => all.filter((x) => x.id !== deleting?.id));
          toast({ title: "Exam deleted", description: deleting?.name });
        }}
      />
    </>
  );
}

function ExamDialog({ exam, onClose, onSave, isNew }: { exam: Exam | null; onClose: () => void; onSave: (e: Exam) => void; isNew: boolean }) {
  const [draft, setDraft] = useState<Exam | null>(exam);
  const [subject, setSubject] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [prev, setPrev] = useState<Exam | null>(exam);
  if (exam !== prev) {
    setPrev(exam);
    setDraft(exam);
    setError(null);
  }
  if (!draft) return <Dialog open={false} onClose={onClose} title="" />;

  function submit() {
    if (!draft) return;
    if (!draft.name.trim() || !draft.short.trim()) return setError("Name and short code are required.");
    if (!draft.subjects.length) return setError("Add at least one subject.");
    onSave(draft);
  }

  return (
    <Dialog
      open={!!exam}
      onClose={onClose}
      size="lg"
      title={isNew ? "New exam" : `Edit ${exam?.name}`}
      footer={
        <>
          <Button variant="secondary" onClick={onClose}>
            Cancel
          </Button>
          <Button onClick={submit}>{isNew ? "Create exam" : "Save changes"}</Button>
        </>
      }
    >
      <div className="grid gap-4 sm:grid-cols-2">
        <Field label="Exam name" htmlFor="ex-name">
          <Input id="ex-name" value={draft.name} onChange={(e) => setDraft({ ...draft, name: e.target.value })} placeholder="e.g. BITSAT" data-autofocus />
        </Field>
        <Field label="Short code" htmlFor="ex-short">
          <Input id="ex-short" value={draft.short} onChange={(e) => setDraft({ ...draft, short: e.target.value })} />
        </Field>
        <Field label="Category" htmlFor="ex-cat">
          <Select id="ex-cat" value={draft.category} onChange={(e) => setDraft({ ...draft, category: e.target.value as Exam["category"] })}>
            {CATEGORIES.map((c) => (
              <option key={c}>{c}</option>
            ))}
          </Select>
        </Field>
        <Field label="Status" htmlFor="ex-status">
          <Select id="ex-status" value={draft.status} onChange={(e) => setDraft({ ...draft, status: e.target.value as PublishStatus })}>
            {STATUSES.map((c) => (
              <option key={c}>{c}</option>
            ))}
          </Select>
        </Field>
        <Field label="Duration (minutes)" htmlFor="ex-dur">
          <Input id="ex-dur" type="number" min={10} value={draft.durationMin} onChange={(e) => setDraft({ ...draft, durationMin: Number(e.target.value) })} />
        </Field>
        <Field label="Total marks" htmlFor="ex-marks">
          <Input id="ex-marks" type="number" min={1} value={draft.totalMarks} onChange={(e) => setDraft({ ...draft, totalMarks: Number(e.target.value) })} />
        </Field>
        <Field label="Next exam date" htmlFor="ex-date">
          <Input id="ex-date" type="date" value={draft.nextExamDate} onChange={(e) => setDraft({ ...draft, nextExamDate: e.target.value })} />
        </Field>
        <div className="sm:col-span-2">
          <label htmlFor="ex-subject" className="text-sm font-medium">
            Subjects
          </label>
          <div className="mt-1.5 flex flex-wrap gap-1.5">
            {draft.subjects.map((s) => (
              <span key={s} className="inline-flex items-center gap-1 rounded-full bg-primary-soft px-2.5 py-1 text-xs font-medium text-primary">
                {s}
                <button type="button" onClick={() => setDraft({ ...draft, subjects: draft.subjects.filter((x) => x !== s) })} aria-label={`Remove ${s}`}>
                  <X className="h-3 w-3" />
                </button>
              </span>
            ))}
          </div>
          <div className="mt-2 flex gap-2">
            <Input
              id="ex-subject"
              value={subject}
              onChange={(e) => setSubject(e.target.value)}
              placeholder="Add a subject and press Enter"
              onKeyDown={(e) => {
                if (e.key === "Enter" && subject.trim()) {
                  e.preventDefault();
                  setDraft({ ...draft, subjects: [...new Set([...draft.subjects, subject.trim()])] });
                  setSubject("");
                }
              }}
            />
            <Button
              variant="secondary"
              type="button"
              onClick={() => {
                if (!subject.trim()) return;
                setDraft({ ...draft, subjects: [...new Set([...draft.subjects, subject.trim()])] });
                setSubject("");
              }}
            >
              Add
            </Button>
          </div>
        </div>
        {error && <p className="text-sm text-danger sm:col-span-2">{error}</p>}
      </div>
    </Dialog>
  );
}

/* --------------------------- Subjects & topics --------------------------- */

export function SubjectsAdmin() {
  return (
    <AdminGate permission="content.edit">
      <SubjectsInner />
    </AdminGate>
  );
}

type Edit = { mode: "chapter"; chapter?: Chapter; subject: string } | { mode: "topic"; chapter: Chapter; topic?: string };

function SubjectsInner() {
  const toast = useToast();
  const [chapters, setChapters] = useState<Chapter[]>(CHAPTERS);
  const subjects = Array.from(new Set(chapters.map((c) => c.subject)));
  const [subject, setSubject] = useState(subjects[0]);
  const [open, setOpen] = useState<Set<string>>(new Set([chapters[0].id]));
  const [edit, setEdit] = useState<Edit | null>(null);
  const [value, setValue] = useState("");
  const [deleting, setDeleting] = useState<{ chapter: Chapter; topic?: string } | null>(null);
  const list = chapters.filter((c) => c.subject === subject);
  const qCount = (chapter: string, topic?: string) => QUESTIONS.filter((q) => q.chapter === chapter && (!topic || q.topic === topic)).length;

  function startEdit(e: Edit) {
    setEdit(e);
    setValue(e.mode === "chapter" ? (e.chapter?.name ?? "") : (e.topic ?? ""));
  }

  function commit() {
    if (!edit || !value.trim()) return;
    const v = value.trim();
    if (edit.mode === "chapter") {
      if (edit.chapter) {
        setChapters((all) => all.map((c) => (c.id === edit.chapter!.id ? { ...c, name: v } : c)));
        toast({ title: "Chapter renamed", description: v });
      } else {
        const id = `ch-${Date.now()}`;
        setChapters((all) => [...all, { id, subject: edit.subject, name: v, topics: [] }]);
        setOpen((o) => new Set(o).add(id));
        toast({ title: "Chapter added", description: `${edit.subject} › ${v}` });
      }
    } else {
      setChapters((all) =>
        all.map((c) => (c.id !== edit.chapter.id ? c : { ...c, topics: edit.topic ? c.topics.map((t) => (t === edit.topic ? v : t)) : [...c.topics, v] })),
      );
      toast({ title: edit.topic ? "Topic renamed" : "Topic added", description: `${edit.chapter.name} › ${v}` });
    }
    setEdit(null);
  }

  return (
    <>
      <PageHeader
        eyebrow="Learning content"
        title="Subjects & topics"
        description="The syllabus tree every question, lesson and analytics report maps to."
        actions={
          <Button onClick={() => startEdit({ mode: "chapter", subject })}>
            <Plus className="h-4 w-4" /> Add chapter
          </Button>
        }
      />
      <div className="grid gap-4 lg:grid-cols-[260px_1fr]">
        <Card className="h-fit p-2">
          <p className="px-3 pb-2 pt-2 text-xs font-semibold uppercase tracking-wider text-muted">Subjects</p>
          <ul>
            {subjects.map((s) => {
              const n = chapters.filter((c) => c.subject === s).length;
              return (
                <li key={s}>
                  <button
                    type="button"
                    onClick={() => setSubject(s)}
                    aria-current={s === subject ? "true" : undefined}
                    className={cn("flex w-full items-center justify-between rounded-lg px-3 py-2 text-sm", s === subject ? "bg-primary-soft font-medium text-primary" : "hover:bg-surface-muted")}
                  >
                    {s}
                    <span className="text-xs text-muted tnum">{n}</span>
                  </button>
                </li>
              );
            })}
          </ul>
        </Card>
        <Card className="p-0">
          <div className="flex items-center justify-between border-b border-border px-5 py-3.5">
            <p className="font-semibold">{subject}</p>
            <p className="text-xs text-muted">
              {list.length} chapters · {list.reduce((a, c) => a + c.topics.length, 0)} topics
            </p>
          </div>
          {list.length === 0 ? (
            <div className="p-6">
              <EmptyState icon={FolderTree} title="No chapters yet" action={<Button onClick={() => startEdit({ mode: "chapter", subject })}>Add the first chapter</Button>} />
            </div>
          ) : (
            <ul className="divide-y divide-border" role="tree" aria-label={`${subject} syllabus`}>
              {list.map((c) => {
                const expanded = open.has(c.id);
                return (
                  <li key={c.id} role="treeitem" aria-expanded={expanded} aria-selected={false}>
                    <div className="group flex items-center gap-2 px-3 py-2.5 hover:bg-surface-muted/50">
                      <button
                        type="button"
                        onClick={() =>
                          setOpen((o) => {
                            const n = new Set(o);
                            if (n.has(c.id)) n.delete(c.id);
                            else n.add(c.id);
                            return n;
                          })
                        }
                        className="flex min-w-0 flex-1 items-center gap-2 text-left"
                        aria-label={`${expanded ? "Collapse" : "Expand"} ${c.name}`}
                      >
                        <ChevronRight className={cn("h-4 w-4 shrink-0 text-muted transition-transform", expanded && "rotate-90")} />
                        <span className="truncate text-sm font-medium">{c.name}</span>
                        <Badge>{c.topics.length} topics</Badge>
                        <span className="hidden text-xs text-muted sm:inline">{qCount(c.name)} questions</span>
                      </button>
                      <div className="flex gap-1 opacity-100 transition-opacity sm:opacity-0 sm:group-hover:opacity-100 sm:group-focus-within:opacity-100">
                        <Button size="xs" variant="ghost" onClick={() => startEdit({ mode: "topic", chapter: c })}>
                          <Plus className="h-3.5 w-3.5" /> Topic
                        </Button>
                        <Button size="xs" variant="ghost" onClick={() => startEdit({ mode: "chapter", chapter: c, subject })} aria-label={`Rename ${c.name}`}>
                          <Pencil className="h-3.5 w-3.5" />
                        </Button>
                        <Button size="xs" variant="ghost" className="text-danger" onClick={() => setDeleting({ chapter: c })} aria-label={`Delete ${c.name}`}>
                          <Trash2 className="h-3.5 w-3.5" />
                        </Button>
                      </div>
                    </div>
                    {expanded && (
                      <ul role="group" className="pb-2">
                        {c.topics.map((t) => (
                          <li key={t} role="treeitem" aria-selected={false} className="group/t ml-9 mr-3 flex items-center gap-2 rounded-lg px-3 py-1.5 text-sm hover:bg-surface-muted/60">
                            <span className="h-1.5 w-1.5 rounded-full bg-border-strong" />
                            <span className="flex-1">{t}</span>
                            <span className="text-xs text-muted tnum">{qCount(c.name, t)} Q</span>
                            <button type="button" onClick={() => startEdit({ mode: "topic", chapter: c, topic: t })} className="rounded p-1 text-muted opacity-100 hover:text-foreground sm:opacity-0 sm:group-hover/t:opacity-100" aria-label={`Rename ${t}`}>
                              <Pencil className="h-3.5 w-3.5" />
                            </button>
                            <button type="button" onClick={() => setDeleting({ chapter: c, topic: t })} className="rounded p-1 text-muted opacity-100 hover:text-danger sm:opacity-0 sm:group-hover/t:opacity-100" aria-label={`Delete ${t}`}>
                              <Trash2 className="h-3.5 w-3.5" />
                            </button>
                          </li>
                        ))}
                        {!c.topics.length && <li className="ml-9 px-3 py-1.5 text-xs text-muted">No topics yet</li>}
                      </ul>
                    )}
                  </li>
                );
              })}
            </ul>
          )}
        </Card>
      </div>
      <Dialog
        open={!!edit}
        onClose={() => setEdit(null)}
        size="sm"
        title={edit?.mode === "chapter" ? (edit.chapter ? "Rename chapter" : `Add chapter to ${edit.subject}`) : edit?.topic ? "Rename topic" : `Add topic to ${edit?.chapter.name}`}
        footer={
          <>
            <Button variant="secondary" onClick={() => setEdit(null)}>
              Cancel
            </Button>
            <Button onClick={commit} disabled={!value.trim()}>
              Save
            </Button>
          </>
        }
      >
        <form
          onSubmit={(e) => {
            e.preventDefault();
            commit();
          }}
        >
          <Field label="Name" htmlFor="node-name">
            <Input id="node-name" value={value} onChange={(e) => setValue(e.target.value)} data-autofocus />
          </Field>
        </form>
      </Dialog>
      <ConfirmDialog
        open={!!deleting}
        onClose={() => setDeleting(null)}
        tone="danger"
        title={deleting?.topic ? `Delete topic “${deleting.topic}”?` : `Delete chapter “${deleting?.chapter.name}”?`}
        description={`${deleting ? qCount(deleting.chapter.name, deleting.topic) : 0} questions are mapped here and will become unmapped.`}
        confirmLabel="Delete"
        onConfirm={() => {
          if (!deleting) return;
          if (deleting.topic) setChapters((all) => all.map((c) => (c.id === deleting.chapter.id ? { ...c, topics: c.topics.filter((t) => t !== deleting.topic) } : c)));
          else setChapters((all) => all.filter((c) => c.id !== deleting.chapter.id));
          toast({ title: "Deleted", description: deleting.topic ?? deleting.chapter.name });
        }}
      />
    </>
  );
}
