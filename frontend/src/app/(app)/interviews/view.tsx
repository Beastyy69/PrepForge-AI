"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { Alert, Badge, Button, Card, CardTitle, EmptyState, Field, Input, LoadState, PageHeader, Select } from "@/components/ui";
import { api, errorMessage } from "@/lib/api";
import { useApi } from "@/lib/use-api";
import { formatDate } from "@/lib/utils";

type Company = { id: number; name: string };
type Resume = { id: number; original_filename: string; status: string };
type Session = { id: number; interview_type: string; mode: string; status: string; created_at: string; questions: number; overall_practice_score: number | null };

const TYPES = [
  ["technical", "Technical"],
  ["hr", "HR"],
  ["behavioural", "Behavioural"],
  ["managerial", "Managerial"],
  ["resume", "Resume-based"],
  ["project", "Project deep-dive"],
  ["company", "Company-specific"],
  ["combined", "Combined"],
  ["ui_ux", "UI/UX design"],
];

const ROLES = [
  "Software Engineer",
  "Software Development Engineer (SDE)",
  "Frontend Developer",
  "Backend Developer",
  "Full Stack Developer",
  "Data Analyst",
  "Data Scientist",
  "Machine Learning Engineer",
  "DevOps / Cloud Engineer",
  "QA / Test Engineer",
  "Cybersecurity Analyst",
  "Business Analyst",
  "Product Manager",
  "UI/UX Designer",
  "Product Designer",
  "Graduate Engineer Trainee",
  "System Engineer",
  "Associate Consultant",
];
const OTHER_ROLE = "__other__";

export default function InterviewsPage() {
  const router = useRouter();
  const companies = useApi(() => api<Company[]>("/companies"));
  const resumes = useApi(() => api<Resume[]>("/resumes"));
  const history = useApi(() => api<{ items: Session[] }>("/interviews"));
  const [form, setForm] = useState({
    interview_type: "technical",
    mode: "practice",
    input_mode: "text",
    difficulty: "medium",
    role_title: "Software Engineer",
    company_id: "",
    resume_id: "",
    max_questions: 5,
    camera_consent: false,
    microphone_consent: false,
  });
  const [roleChoice, setRoleChoice] = useState(ROLES[0]);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const needsResume = form.interview_type === "resume" || form.interview_type === "project";
  const needsCompany = form.interview_type === "company";
  const parsedResumes = resumes.data?.filter((r) => r.status === "parsed") ?? [];
  const missingConsent =
    (form.input_mode !== "text" && !form.microphone_consent) || (form.input_mode === "video" && !form.camera_consent);

  async function start(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      const s = await api<{ id: number }>("/interviews", {
        method: "POST",
        body: {
          ...form,
          company_id: form.company_id ? Number(form.company_id) : null,
          resume_id: form.resume_id ? Number(form.resume_id) : null,
          role_title: form.role_title || null,
        },
      });
      router.push(`/interviews/room?id=${s.id}`);
    } catch (err) {
      setError(errorMessage(err));
      setBusy(false);
    }
  }

  return (
    <>
      <PageHeader title="Interview practice" description="One question at a time, with follow-ups based on your answers." />
      <Card>
        <form onSubmit={start} className="space-y-4">
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            <Field label="Interview type" htmlFor="type">
              <Select id="type" value={form.interview_type} onChange={(e) => {
                const t = e.target.value;
                // UI/UX interview: default the role to a designer role (user can still change it).
                setForm({ ...form, interview_type: t, role_title: t === "ui_ux" && !form.role_title.includes("Design") ? "UI/UX Designer" : form.role_title });
              }}>
                {TYPES.map(([v, l]) => <option key={v} value={v}>{l}</option>)}
              </Select>
            </Field>
            <Field label="Mode" htmlFor="mode" hint={form.mode === "practice" ? "Feedback after every answer." : "Feedback only at the end, fewer follow-ups."}>
              <Select id="mode" value={form.mode} onChange={(e) => setForm({ ...form, mode: e.target.value })}>
                <option value="practice">Practice</option>
                <option value="realistic">Realistic</option>
              </Select>
            </Field>
            <Field label="Difficulty" htmlFor="difficulty">
              <Select id="difficulty" value={form.difficulty} onChange={(e) => setForm({ ...form, difficulty: e.target.value })}>
                <option value="easy">Easy</option>
                <option value="medium">Medium</option>
                <option value="hard">Hard</option>
              </Select>
            </Field>
            <Field label="Target role" htmlFor="role">
              <Select
                id="role"
                value={roleChoice}
                onChange={(e) => {
                  setRoleChoice(e.target.value);
                  setForm({ ...form, role_title: e.target.value === OTHER_ROLE ? "" : e.target.value });
                }}
              >
                {ROLES.map((r) => (
                  <option key={r} value={r}>{r}</option>
                ))}
                <option value={OTHER_ROLE}>Other (type your own)</option>
              </Select>
              {roleChoice === OTHER_ROLE && (
                <Input
                  aria-label="Custom target role"
                  className="mt-2"
                  maxLength={120}
                  placeholder="e.g. Embedded Systems Engineer"
                  value={form.role_title}
                  onChange={(e) => setForm({ ...form, role_title: e.target.value })}
                />
              )}
            </Field>
            <Field label="Main questions" htmlFor="maxq">
              <Input id="maxq" type="number" min={1} max={15} value={form.max_questions} onChange={(e) => setForm({ ...form, max_questions: Number(e.target.value) })} />
            </Field>
            <Field label="Answer by" htmlFor="input">
              <Select id="input" value={form.input_mode} onChange={(e) => setForm({ ...form, input_mode: e.target.value })}>
                <option value="text">Typing (text)</option>
                <option value="voice">Voice (with typed fallback)</option>
                <option value="video">Video call (camera + voice)</option>
              </Select>
            </Field>
            {needsCompany && (
              <Field label="Company" htmlFor="company">
                <Select id="company" required value={form.company_id} onChange={(e) => setForm({ ...form, company_id: e.target.value })}>
                  <option value="">Choose...</option>
                  {companies.data?.map((c) => <option key={c.id} value={c.id}>{c.name}</option>)}
                </Select>
              </Field>
            )}
            {(needsResume || form.interview_type === "combined") && (
              <Field label={needsResume ? "Resume" : "Resume (optional)"} htmlFor="resume">
                <Select id="resume" required={needsResume} value={form.resume_id} onChange={(e) => setForm({ ...form, resume_id: e.target.value })}>
                  <option value="">{parsedResumes.length ? "Choose..." : "No parsed resumes"}</option>
                  {parsedResumes.map((r) => <option key={r.id} value={r.id}>{r.original_filename}</option>)}
                </Select>
              </Field>
            )}
          </div>
          {needsResume && !parsedResumes.length && (
            <Alert tone="warning">Upload a resume on the <Link href="/resumes" className="text-primary underline">Resumes</Link> page first.</Alert>
          )}

          <fieldset className="space-y-2 rounded-md border border-border p-3">
            <legend className="px-1 text-sm font-semibold">Optional consent</legend>
            <label className="flex items-start gap-2 text-sm">
              <input type="checkbox" className="mt-1" checked={form.microphone_consent} onChange={(e) => setForm({ ...form, microphone_consent: e.target.checked })} />
              <span>
                <strong>Microphone:</strong> record my spoken answers and send the audio to the configured speech-to-text service for transcription.
                Audio is not stored; only the transcript is saved. Required for voice mode.
              </span>
            </label>
            <label className="flex items-start gap-2 text-sm">
              <input type="checkbox" className="mt-1" checked={form.camera_consent} onChange={(e) => setForm({ ...form, camera_consent: e.target.checked })} />
              <span>
                <strong>Camera and focus reminders:</strong> analyse my camera feed <em>in this browser only</em> for face visibility,
                head direction, other people in view, framing and lighting, and give spoken reminders if I look away (can be switched off
                during the interview). No video, images or face data leave the device; only summary numbers are saved. Never used in any score.
              </span>
            </label>
          </fieldset>
          {error && <Alert tone="danger">{error}</Alert>}
          {missingConsent && (
            <Alert tone="info">
              {form.input_mode === "video"
                ? "A video-call interview needs both microphone and camera consent below."
                : "Voice mode needs microphone consent below."}
            </Alert>
          )}
          <Button type="submit" loading={busy} disabled={missingConsent}>
            {form.input_mode === "video" ? "Join video interview" : "Start interview"}
          </Button>
        </form>
      </Card>

      <h2 className="mb-3 mt-8 text-lg font-semibold">Past interviews</h2>
      <LoadState loading={history.loading} error={history.error} onRetry={history.reload} />
      {history.data?.items.length === 0 && <EmptyState title="No interviews yet" />}
      <ul className="space-y-2">
        {history.data?.items.map((s) => (
          <li key={s.id}>
            <Card className="flex flex-wrap items-center justify-between gap-2 p-4">
              <div>
                <CardTitle className="capitalize">{TYPES.find(([v]) => v === s.interview_type)?.[1] ?? s.interview_type} interview</CardTitle>
                <p className="text-xs text-muted">{formatDate(s.created_at)} · {s.mode} · {s.questions} questions</p>
              </div>
              <div className="flex items-center gap-2">
                {s.overall_practice_score != null && <Badge tone="primary">Practice score {s.overall_practice_score}/5</Badge>}
                <Link className="text-sm text-primary underline" href={s.status === "active" ? `/interviews/room?id=${s.id}` : `/interviews/report?id=${s.id}`}>
                  {s.status === "active" ? "Continue" : "View report"}
                </Link>
              </div>
            </Card>
          </li>
        ))}
      </ul>
    </>
  );
}
