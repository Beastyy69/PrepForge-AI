"use client";

import { Trash2, Upload } from "lucide-react";
import { useRef, useState } from "react";
import { Alert, Badge, Button, Card, CardTitle, EmptyState, LoadState, PageHeader } from "@/components/ui";
import { api, errorMessage } from "@/lib/api";
import { useApi } from "@/lib/use-api";
import { formatDate } from "@/lib/utils";

type Contact = {
  name: string | null;
  email: string | null;
  phone: string | null;
  linkedin: string | null;
  github: string | null;
  portfolio: string | null;
  coding_profiles: string[];
};
// Resumes parsed before the parser upgrade only have the first block of fields.
type Parsed = {
  skills: string[];
  education: string[];
  experience: string[];
  internships: string[];
  projects: { name: string; details: string[]; tech?: string[]; dates?: string | null }[];
  certifications: string[];
  method: string;
  contact?: Contact;
  summary?: string | null;
  achievements?: string[];
  positions?: string[];
  coursework?: string[];
  publications?: string[];
  languages?: string[];
};
type Resume = { id: number; original_filename: string; size_bytes: number; page_count: number; status: string; status_message: string | null; parsed: Parsed | null; created_at: string };

const MAX_MB = 5;

export default function ResumesPage() {
  const { data, loading, error, reload } = useApi(() => api<Resume[]>("/resumes"));
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState<{ tone: "danger" | "success"; text: string } | null>(null);
  const [confirmId, setConfirmId] = useState<number | null>(null);
  const input = useRef<HTMLInputElement>(null);

  async function upload(file: File) {
    if (file.type !== "application/pdf") return setMessage({ tone: "danger", text: "Please choose a PDF file." });
    if (file.size > MAX_MB * 1024 * 1024) return setMessage({ tone: "danger", text: `The file is larger than ${MAX_MB} MB.` });
    setBusy(true);
    setMessage(null);
    const form = new FormData();
    form.append("file", file);
    try {
      const r = await api<Resume>("/resumes", { method: "POST", body: form });
      setMessage(r.status === "parsed" ? { tone: "success", text: "Resume uploaded and parsed." } : { tone: "danger", text: r.status_message ?? "Could not read text." });
      reload();
    } catch (e) {
      setMessage({ tone: "danger", text: errorMessage(e) });
    } finally {
      setBusy(false);
      if (input.current) input.current.value = "";
    }
  }

  async function remove(id: number) {
    try {
      await api(`/resumes/${id}`, { method: "DELETE" });
      setMessage({ tone: "success", text: "Resume and its extracted text were deleted." });
      setConfirmId(null);
      reload();
    } catch (e) {
      setMessage({ tone: "danger", text: errorMessage(e) });
    }
  }

  return (
    <>
      <PageHeader title="Resumes" description="Upload a text-based PDF to get interview questions about your own projects and skills." />
      <Card className="mb-4">
        <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
          <div className="text-sm text-muted">
            <p>PDF only, up to {MAX_MB} MB and 10 pages. Scanned or image-only PDFs cannot be read (no OCR).</p>
            <p className="mt-1">Privacy: the PDF file itself is not stored. Only the extracted text and detected sections are kept, and you can delete them at any time.</p>
          </div>
          <input
            ref={input}
            type="file"
            accept="application/pdf"
            className="sr-only"
            id="resume-file"
            onChange={(e) => e.target.files?.[0] && upload(e.target.files[0])}
          />
          <Button loading={busy} onClick={() => input.current?.click()}>
            <Upload className="h-4 w-4" aria-hidden /> Upload PDF
          </Button>
        </div>
      </Card>
      {message && <Alert tone={message.tone} className="mb-4">{message.text}</Alert>}
      <LoadState loading={loading} error={error} onRetry={reload} />
      {data?.length === 0 && <EmptyState title="No resumes uploaded">Upload one to try a resume-based interview.</EmptyState>}
      <ul className="space-y-4">
        {data?.map((r) => (
          <li key={r.id}>
            <Card>
              <div className="flex flex-wrap items-start justify-between gap-2">
                <div>
                  <CardTitle>{r.original_filename}</CardTitle>
                  <p className="text-xs text-muted">{r.page_count} page(s) · {(r.size_bytes / 1024).toFixed(0)} KB · {formatDate(r.created_at)}</p>
                </div>
                <div className="flex items-center gap-2">
                  <Badge tone={r.status === "parsed" ? "success" : "danger"}>{r.status === "parsed" ? "Parsed" : r.status === "no_text" ? "No text found" : "Failed"}</Badge>
                  {confirmId === r.id ? (
                    <>
                      <Button size="sm" variant="danger" onClick={() => remove(r.id)}>Confirm delete</Button>
                      <Button size="sm" variant="secondary" onClick={() => setConfirmId(null)}>Cancel</Button>
                    </>
                  ) : (
                    <Button size="sm" variant="ghost" onClick={() => setConfirmId(r.id)} aria-label={`Delete ${r.original_filename}`}>
                      <Trash2 className="h-4 w-4" aria-hidden /> Delete
                    </Button>
                  )}
                </div>
              </div>
              {r.status_message && <Alert tone="warning" className="mt-3">{r.status_message}</Alert>}
              {r.parsed && <ParsedResume parsed={r.parsed} />}
            </Card>
          </li>
        ))}
      </ul>
    </>
  );
}

function ParsedResume({ parsed }: { parsed: Parsed }) {
  const c = parsed.contact;
  const links = c ? [c.email, c.phone, c.linkedin, c.github, c.portfolio, ...(c.coding_profiles ?? [])].filter(Boolean) : [];
  const optional: [string, string[] | undefined][] = [
    ["Achievements", parsed.achievements],
    ["Positions of responsibility", parsed.positions],
    ["Coursework", parsed.coursework],
    ["Publications", parsed.publications],
    ["Languages", parsed.languages],
  ];
  return (
    <div className="mt-4 grid gap-4 md:grid-cols-2">
      {c && (c.name || links.length > 0) && (
        <Section title="Contact">
          <p className="mt-1 text-sm">{c.name ?? "Name not detected"}</p>
          {links.length > 0 && <p className="mt-0.5 break-all text-sm text-muted">{links.join(" · ")}</p>}
        </Section>
      )}
      {parsed.summary && (
        <Section title="Summary">
          <p className="mt-1 text-sm text-muted">{parsed.summary}</p>
        </Section>
      )}
      <Section title="Skills">
        {parsed.skills.length ? (
          <div className="mt-1 flex flex-wrap gap-1.5">{parsed.skills.map((s) => <Badge key={s} tone="primary">{s}</Badge>)}</div>
        ) : (
          <p className="mt-1 text-sm text-muted">Not detected</p>
        )}
      </Section>
      <Section title="Projects">
        {parsed.projects.length ? (
          <ul className="mt-1 space-y-2 text-sm">
            {parsed.projects.map((p, i) => (
              <li key={i}>
                <p className="font-medium">
                  {p.name}
                  {p.dates && <span className="ml-1.5 text-xs font-normal text-muted">{p.dates}</span>}
                </p>
                {p.tech && p.tech.length > 0 && <p className="text-xs text-muted">{p.tech.join(", ")}</p>}
                {p.details.length > 0 && (
                  <ul className="mt-0.5 list-disc space-y-0.5 pl-5 text-muted">{p.details.map((d, j) => <li key={j}>{d}</li>)}</ul>
                )}
              </li>
            ))}
          </ul>
        ) : (
          <p className="mt-1 text-sm text-muted">Not detected</p>
        )}
      </Section>
      <Section title="Education" items={parsed.education} />
      <Section title="Experience" items={parsed.experience} />
      <Section title="Internships" items={parsed.internships} />
      <Section title="Certifications" items={parsed.certifications} />
      {optional.map(([title, items]) => (items && items.length ? <Section key={title} title={title} items={items} /> : null))}
      <p className="text-xs text-muted md:col-span-2">Detection method: {parsed.method}</p>
    </div>
  );
}

function Section({ title, items, children }: { title: string; items?: string[]; children?: React.ReactNode }) {
  return (
    <div>
      <h3 className="text-sm font-semibold">{title}</h3>
      {children ??
        (items && items.length ? (
          <ul className="mt-1 list-disc space-y-0.5 pl-5 text-sm">{items.map((i, idx) => <li key={idx}>{i}</li>)}</ul>
        ) : (
          <p className="mt-1 text-sm text-muted">Not detected</p>
        ))}
    </div>
  );
}
