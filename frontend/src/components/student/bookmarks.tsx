"use client";

import { Bookmark, Eye, NotebookPen, Trash2 } from "lucide-react";
import { useMemo, useState } from "react";
import { Badge, Button, Card, EmptyState, LinkButton, PageHeader, SearchInput, SegmentedControl, Textarea, useToast } from "@/components/ui";
import { type Question, QUESTIONS } from "@/lib/mock/questions";
import { fmtDay } from "@/lib/mock/student";
import { useStudentStore } from "@/lib/mock/student-store";
import { QuestionDialog } from "./question-bank";

export function Bookmarks() {
  const store = useStudentStore();
  const toast = useToast();
  const [subject, setSubject] = useState("All");
  const [search, setSearch] = useState("");
  const [open, setOpen] = useState<Question | null>(null);
  const [editing, setEditing] = useState<string | null>(null);
  const [note, setNote] = useState("");

  const items = useMemo(
    () =>
      store.bookmarks
        .map((b) => ({ ...b, q: QUESTIONS.find((q) => q.id === b.id) }))
        .filter((b): b is typeof b & { q: Question } => !!b.q)
        .filter((b) => subject === "All" || b.q.subject === subject)
        .filter((b) => !search || `${b.q.text} ${b.note} ${b.q.chapter}`.toLowerCase().includes(search.toLowerCase())),
    [store.bookmarks, subject, search],
  );

  return (
    <>
      <PageHeader eyebrow="Bookmarks" title="Saved questions & notes" description="Your personal collection for the final weeks before the exam." />
      <div className="mb-4 flex flex-col gap-3 md:flex-row md:items-center">
        <SearchInput value={search} onChange={setSearch} placeholder="Search bookmarks and notes" className="flex-1" />
        <SegmentedControl label="Filter by subject" value={subject} onChange={setSubject} options={["All", "Physics", "Chemistry", "Mathematics", "Biology"].map((s) => ({ value: s, label: s }))} />
      </div>
      {items.length === 0 ? (
        <EmptyState
          icon={Bookmark}
          title={store.bookmarks.length ? "No bookmarks match" : "No bookmarks yet"}
          action={
            <LinkButton href="/dashboard/question-bank" variant="secondary">
              Browse the question bank
            </LinkButton>
          }
        >
          Tap the bookmark icon on any question to save it here with your own notes.
        </EmptyState>
      ) : (
        <div className="grid gap-4 lg:grid-cols-2">
          {items.map((b) => (
            <Card key={b.id} className="flex flex-col">
              <div className="flex flex-wrap items-center gap-1.5">
                <span className="font-mono text-[11px] text-muted">{b.id}</span>
                <Badge>{b.q.subject}</Badge>
                <Badge tone={b.q.difficulty === "Hard" ? "danger" : b.q.difficulty === "Medium" ? "warning" : "success"}>{b.q.difficulty}</Badge>
                <span className="ml-auto text-xs text-muted">Saved {fmtDay(b.savedAt, { day: "numeric", month: "short" })}</span>
              </div>
              <p className="mt-3 line-clamp-3 text-sm leading-relaxed">{b.q.text}</p>
              <p className="mt-1.5 text-xs text-muted">
                {b.q.chapter} › {b.q.topic}
              </p>
              {editing === b.id ? (
                <div className="mt-3 space-y-2">
                  <Textarea aria-label="Note" value={note} onChange={(e) => setNote(e.target.value)} className="min-h-20" autoFocus />
                  <div className="flex justify-end gap-2">
                    <Button size="sm" variant="ghost" onClick={() => setEditing(null)}>
                      Cancel
                    </Button>
                    <Button
                      size="sm"
                      onClick={() => {
                        store.setBookmarkNote(b.id, note.trim());
                        setEditing(null);
                        toast({ title: "Note saved" });
                      }}
                    >
                      Save note
                    </Button>
                  </div>
                </div>
              ) : (
                b.note && <p className="mt-3 rounded-lg border-l-2 border-[#9fd12f] bg-accent-soft/60 px-3 py-2 text-sm text-foreground/85">{b.note}</p>
              )}
              <div className="mt-auto flex flex-wrap gap-2 pt-4">
                <Button size="sm" variant="secondary" onClick={() => setOpen(b.q)}>
                  <Eye className="h-3.5 w-3.5" /> Re-attempt
                </Button>
                <Button
                  size="sm"
                  variant="ghost"
                  onClick={() => {
                    setEditing(b.id);
                    setNote(b.note);
                  }}
                >
                  <NotebookPen className="h-3.5 w-3.5" /> {b.note ? "Edit note" : "Add note"}
                </Button>
                <Button
                  size="sm"
                  variant="ghost"
                  className="ml-auto text-danger"
                  onClick={() => {
                    store.toggleBookmark(b.id);
                    toast({ title: "Bookmark removed", action: { label: "Undo", onClick: () => store.toggleBookmark(b.id) } });
                  }}
                >
                  <Trash2 className="h-3.5 w-3.5" /> Remove
                </Button>
              </div>
            </Card>
          ))}
        </div>
      )}
      <QuestionDialog q={open} onClose={() => setOpen(null)} />
    </>
  );
}
