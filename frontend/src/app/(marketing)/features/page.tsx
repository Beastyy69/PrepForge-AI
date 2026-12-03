import { ArrowRight, Bell, BookOpen, Bookmark, CheckCircle2, Clock, Flag, Layers, ShieldCheck, Smartphone, Users } from "lucide-react";
import type { Metadata } from "next";
import { Container, ExamChips, FEATURES, FinalCta, PageHero, SectionHeading } from "@/components/marketing/sections";
import { LinkButton } from "@/components/ui";
import { cn } from "@/lib/utils";

export const metadata: Metadata = {
  title: "Features",
  description: "Adaptive study plans, AI practice tutor, real-pattern mock tests, analytics, weak-topic detection and spaced revision — all in one exam-prep workspace.",
  alternates: { canonical: "/features" },
};

const DEEP_DIVES = [
  {
    id: "study-plan",
    eyebrow: "Study plan",
    title: "A plan that adapts every night.",
    text: "Tell PrepForge your exam date and daily hours. It sequences chapters by exam weightage and your mastery, then rebalances the week whenever you finish early, fall behind or a mock reveals a gap.",
    points: ["Calendar and timeline views", "One-click rescheduling of missed tasks", "Coaching timetable import"],
    visual: "plan",
  },
  {
    id: "mock-tests",
    eyebrow: "Mock tests",
    title: "Practise under the exact exam conditions.",
    text: "Full-length and chapter-wise tests with the official marking scheme, section timers, a question palette and mark-for-review. Results arrive instantly with percentile, time analysis and explanations.",
    points: ["Negative marking and numeric-answer support", "Attempt-by-attempt comparison", "Guided mistake review after every test"],
    visual: "mock",
  },
  {
    id: "analytics",
    eyebrow: "Analytics",
    title: "Know where every mark went.",
    text: "Score trends, accuracy by subject and chapter, time per question and difficulty breakdown — summarised in plain language with the two or three changes that will move your score most.",
    points: ["Chapter mastery heatmap", "Speed vs accuracy quadrant", "Weekly AI progress report"],
    visual: "analytics",
  },
] as const;

function Visual({ kind }: { kind: (typeof DEEP_DIVES)[number]["visual"] }) {
  if (kind === "plan")
    return (
      <div className="space-y-2.5">
        {[
          ["07:00", "Rotational Motion · Learn", "Physics", true],
          ["09:30", "Equilibrium · 30 MCQs", "Chemistry", true],
          ["16:00", "Definite Integration drill", "Mathematics", false],
          ["18:30", "VSEPR flashcards", "Chemistry", false],
        ].map(([t, title, subj, done]) => (
          <div key={t as string} className="flex items-center gap-3 rounded-xl border border-border bg-surface p-3">
            <span className="w-12 text-xs font-medium text-muted tnum">{t as string}</span>
            <CheckCircle2 className={cn("h-4 w-4", done ? "text-success" : "text-border-strong")} />
            <div className="min-w-0 flex-1">
              <p className={cn("truncate text-sm font-medium", done && "text-muted line-through")}>{title as string}</p>
              <p className="text-xs text-muted">{subj as string}</p>
            </div>
          </div>
        ))}
      </div>
    );
  if (kind === "mock")
    return (
      <div className="rounded-xl border border-border bg-surface p-4">
        <div className="flex items-center justify-between text-sm">
          <span className="font-medium">Physics · Section A</span>
          <span className="flex items-center gap-1 rounded-md bg-primary-soft px-2 py-0.5 font-mono text-xs text-primary">
            <Clock className="h-3 w-3" /> 01:42:18
          </span>
        </div>
        <div className="mt-4 grid grid-cols-6 gap-1.5 sm:grid-cols-10">
          {Array.from({ length: 30 }).map((_, i) => {
            const s = i < 14 ? (i % 5 === 3 ? "review" : "answered") : i === 14 ? "current" : i % 7 === 2 ? "skipped" : "none";
            return (
              <span
                key={i}
                className={cn(
                  "grid h-7 place-items-center rounded-md text-[11px] font-medium tnum",
                  s === "answered" && "bg-success text-white",
                  s === "review" && "bg-[#7c5cf5] text-white",
                  s === "current" && "bg-primary text-white ring-2 ring-primary/30",
                  s === "skipped" && "bg-danger-soft text-danger",
                  s === "none" && "bg-surface-muted text-muted",
                )}
              >
                {i + 1}
              </span>
            );
          })}
        </div>
        <div className="mt-4 flex flex-wrap gap-3 text-[11px] text-muted">
          <span className="flex items-center gap-1"><span className="h-2 w-2 rounded-sm bg-success" />Answered</span>
          <span className="flex items-center gap-1"><span className="h-2 w-2 rounded-sm bg-[#7c5cf5]" />Marked for review</span>
          <span className="flex items-center gap-1"><span className="h-2 w-2 rounded-sm bg-danger-soft" />Visited, not answered</span>
        </div>
      </div>
    );
  return (
    <div className="rounded-xl border border-border bg-surface p-4">
      <p className="text-sm font-medium">Accuracy by subject</p>
      {[
        ["Chemistry", 74],
        ["Physics", 66],
        ["Mathematics", 59],
      ].map(([s, v]) => (
        <div key={s as string} className="mt-3">
          <div className="flex justify-between text-xs">
            <span>{s as string}</span>
            <span className="font-medium tnum">{v as number}%</span>
          </div>
          <div className="mt-1 h-2 rounded-full bg-surface-muted">
            <div className="h-2 rounded-full bg-primary" style={{ width: `${v}%` }} />
          </div>
        </div>
      ))}
      <p className="mt-4 rounded-lg bg-primary-soft p-3 text-xs leading-relaxed text-foreground/80">
        Mathematics accuracy dropped on <strong>Hard</strong> questions (41%). You spend 2m 51s on them — skip and return after Section B.
      </p>
    </div>
  );
}

const MORE = [
  { icon: BookOpen, title: "48,000+ question bank", text: "Filter by exam, subject, chapter, difficulty, type and status." },
  { icon: Bookmark, title: "Bookmarks & notes", text: "Save tricky questions with your own notes for the last week." },
  { icon: Flag, title: "Report a problem", text: "Flag any question; our faculty review every report within 48 hours." },
  { icon: Bell, title: "Smart reminders", text: "Nudges for due revision, upcoming mocks and broken streaks." },
  { icon: Smartphone, title: "Works on any device", text: "Practise on your phone, take mocks on a laptop, progress syncs." },
  { icon: Users, title: "Institution workspace", text: "Batches, teacher dashboards, custom tests and parent reports." },
  { icon: ShieldCheck, title: "Private by default", text: "Your data is never sold. Export or delete it any time." },
  { icon: Layers, title: "Exam-pattern accuracy", text: "Marking schemes, sections and timing match each exam." },
];

export default function FeaturesPage() {
  return (
    <>
      <PageHero
        eyebrow="Features"
        title="Built around how toppers actually prepare."
        description="Plan, practise, test and revise in one place — with AI that turns your results into the next right step."
      >
        <div className="mt-8">
          <ExamChips dark />
        </div>
      </PageHero>

      <section className="bg-background py-20" id="exams">
        <Container>
          <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
            {FEATURES.map((f) => (
              <a key={f.title} href={`#${f.anchor}`} id={DEEP_DIVES.some((d) => d.id === f.anchor) ? undefined : f.anchor} className="group scroll-mt-24 rounded-3xl border border-border bg-surface p-6 shadow-card transition-[border-color,transform] hover:-translate-y-0.5 hover:border-primary/40">
                <span className="grid h-10 w-10 place-items-center rounded-xl bg-primary-soft text-primary">
                  <f.icon className="h-5 w-5" aria-hidden />
                </span>
                <h2 className="mt-4 font-semibold">{f.title}</h2>
                <p className="mt-1.5 text-sm leading-relaxed text-muted">{f.text}</p>
              </a>
            ))}
          </div>
        </Container>
      </section>

      {DEEP_DIVES.map((d, i) => (
        <section key={d.id} id={d.id} className={cn("scroll-mt-20 py-20 sm:py-24", i % 2 === 0 ? "bg-surface" : "bg-background")}>
          <Container className="grid items-center gap-12 lg:grid-cols-2">
            <div className={cn(i % 2 === 1 && "lg:order-2")}>
              <SectionHeading center={false} eyebrow={d.eyebrow} title={d.title} description={d.text} />
              <ul className="mt-6 space-y-3">
                {d.points.map((p) => (
                  <li key={p} className="flex gap-2.5 text-[15px]">
                    <CheckCircle2 className="mt-0.5 h-5 w-5 shrink-0 text-primary" aria-hidden />
                    {p}
                  </li>
                ))}
              </ul>
            </div>
            <div className="rounded-3xl border border-border bg-surface-muted/60 p-5 sm:p-8">
              <Visual kind={d.visual} />
            </div>
          </Container>
        </section>
      ))}

      <section className="bg-surface py-20">
        <Container>
          <SectionHeading eyebrow="And much more" title="Thoughtful details in every corner" />
          <div className="mt-12 grid gap-x-8 gap-y-10 sm:grid-cols-2 lg:grid-cols-4">
            {MORE.map((m) => (
              <div key={m.title}>
                <m.icon className="h-5 w-5 text-primary" aria-hidden />
                <h3 className="mt-3 font-semibold">{m.title}</h3>
                <p className="mt-1 text-sm leading-relaxed text-muted">{m.text}</p>
              </div>
            ))}
          </div>
          <div className="mt-14 flex justify-center">
            <LinkButton href="/signup" size="lg">
              Start free <ArrowRight className="h-4 w-4" />
            </LinkButton>
          </div>
        </Container>
      </section>
      <FinalCta />
    </>
  );
}

