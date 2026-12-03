import {
  ArrowRight,
  BarChart3,
  Brain,
  CalendarClock,
  CheckCircle2,
  ChevronDown,
  Crosshair,
  Quote,
  Repeat,
  ShieldCheck,
  Sparkles,
  Star,
  Target,
  Timer,
} from "lucide-react";
import { BrandMark } from "@/components/brand/brand-logo";
import { LinkButton } from "@/components/ui";
import { cn } from "@/lib/utils";
import { DashboardPreview } from "./dashboard-preview";

export const EXAM_CHIPS = ["JEE Main", "NEET UG", "CAT", "GATE", "UPSC Prelims", "Placements"];

export function Container({ className, children }: { className?: string; children: React.ReactNode }) {
  return <div className={cn("mx-auto max-w-7xl px-4 sm:px-6 lg:px-8", className)}>{children}</div>;
}

export function Eyebrow({ children, dark }: { children: React.ReactNode; dark?: boolean }) {
  return <p className={cn("text-xs font-semibold uppercase tracking-[0.16em]", dark ? "text-[#c9f65b]" : "text-primary")}>{children}</p>;
}

export function SectionHeading({ eyebrow, title, description, dark, center = true }: { eyebrow?: string; title: React.ReactNode; description?: React.ReactNode; dark?: boolean; center?: boolean }) {
  return (
    <div className={cn("max-w-2xl", center && "mx-auto text-center")}>
      {eyebrow && <Eyebrow dark={dark}>{eyebrow}</Eyebrow>}
      <h2 className={cn("mt-3 text-3xl font-semibold tracking-tight text-balance sm:text-4xl", dark ? "text-white" : "text-foreground")}>{title}</h2>
      {description && <p className={cn("mt-4 text-base leading-relaxed sm:text-lg", dark ? "text-white/60" : "text-muted")}>{description}</p>}
    </div>
  );
}

/* ---------------------------------- Hero ---------------------------------- */

export function Hero() {
  return (
    <section className="relative isolate overflow-hidden bg-navy-950 pb-20 pt-14 sm:pt-20 lg:pb-28">
      <div className="bg-grid-dark mask-fade-b absolute inset-0 -z-10" />
      <div className="absolute left-1/2 top-[-12%] -z-10 h-[520px] w-[900px] -translate-x-1/2 rounded-full bg-[#3559f5]/25 blur-[120px]" />
      <Container>
        <div className="mx-auto max-w-3xl text-center">
          <a
            href="#how-it-works"
            className="group inline-flex items-center gap-2 rounded-full border border-white/10 bg-white/5 py-1 pl-1 pr-3 text-xs text-white/75 transition-colors hover:border-white/20"
          >
            <span className="rounded-full bg-[#c9f65b] px-2 py-0.5 text-[11px] font-semibold text-[#101116]">New</span>
            Adaptive mock analysis for the 2027 exam season
            <ArrowRight className="h-3.5 w-3.5 transition-transform group-hover:translate-x-0.5" aria-hidden />
          </a>
          <h1 className="mt-7 text-[40px] font-semibold leading-[1.05] tracking-[-0.03em] text-white text-balance sm:text-6xl lg:text-[68px]">
            Exam prep that knows <span className="text-[#8ea2fb]">exactly</span> what you should study next.
          </h1>
          <p className="mx-auto mt-6 max-w-2xl text-base leading-relaxed text-white/65 sm:text-lg">
            PrepForge AI builds your daily plan, generates practice at the right difficulty, runs real-pattern mock tests and turns every mistake into a
            focused revision task — for JEE, NEET, CAT, GATE, UPSC and placements.
          </p>
          <div className="mt-9 flex flex-col items-center justify-center gap-3 sm:flex-row">
            <LinkButton href="/signup" size="lg" className="w-full sm:w-auto">
              Start preparing free <ArrowRight className="h-4 w-4" />
            </LinkButton>
            <LinkButton href="/login?demo=student" size="lg" variant="outline-dark" className="w-full sm:w-auto">
              Explore the live demo
            </LinkButton>
          </div>
          <p className="mt-4 text-xs text-white/45">Free plan forever · No credit card · Set up in 2 minutes</p>
        </div>
        <div className="mx-auto mt-14 max-w-5xl sm:mt-16">
          <DashboardPreview />
        </div>
      </Container>
    </section>
  );
}

/* ------------------------------ Trust strip ------------------------------ */

const INSTITUTES = ["Vidyapeeth Academy", "Apex Classes, Kota", "Northfield Junior College", "Sankalp IAS Circle", "BrightPath Institute", "Delta Science Hub"];

export function TrustStrip() {
  const stats = [
    ["58,000+", "students preparing"],
    ["6.1M", "questions attempted"],
    ["+31", "avg. marks gained in 8 weeks"],
    ["4.8/5", "from 3,900 reviews"],
  ];
  return (
    <section aria-label="Trusted by students and institutes" className="border-b border-border bg-surface">
      <Container className="py-12">
        <dl className="grid grid-cols-2 gap-y-8 lg:grid-cols-4">
          {stats.map(([n, l]) => (
            <div key={l} className="border-l border-border pl-5 first:border-l-0 lg:first:border-l-0 [&:nth-child(3)]:border-l-0 lg:[&:nth-child(3)]:border-l">
              <dt className="sr-only">{l}</dt>
              <dd className="text-3xl font-semibold tracking-tight tnum">{n}</dd>
              <dd className="mt-1 text-sm text-muted">{l}</dd>
            </div>
          ))}
        </dl>
        <div className="mt-10 border-t border-border pt-8">
          <p className="text-center text-xs font-medium uppercase tracking-[0.14em] text-muted">Used by students and partner institutes across India</p>
          <ul className="mt-5 flex flex-wrap items-center justify-center gap-x-10 gap-y-3">
            {INSTITUTES.map((n) => (
              <li key={n} className="text-[15px] font-semibold tracking-tight text-foreground/40">
                {n}
              </li>
            ))}
          </ul>
        </div>
      </Container>
    </section>
  );
}

/* ------------------------------- Features ------------------------------- */

export const FEATURES = [
  { icon: CalendarClock, title: "Adaptive study plan", text: "A day-by-day plan built from your exam date, syllabus coverage and weak areas. Miss a day and it reschedules itself.", anchor: "study-plan" },
  { icon: Brain, title: "AI practice tutor", text: "Generate questions at the right difficulty, ask for a hint instead of the answer, and get step-by-step explanations.", anchor: "ai-tutor" },
  { icon: Timer, title: "Real-pattern mock tests", text: "Timed, full-length mocks with the exam's marking scheme, question palette, mark-for-review and an instant percentile.", anchor: "mock-tests" },
  { icon: BarChart3, title: "Analytics that explain", text: "Score trends, accuracy by chapter and time per question — with a plain-language note on what changed and why.", anchor: "analytics" },
  { icon: Crosshair, title: "Weak-topic detection", text: "Every mistake is tagged to a concept. PrepForge finds the 3–5 topics costing you the most marks right now.", anchor: "weak-topics" },
  { icon: Repeat, title: "Spaced revision", text: "Flashcards and quick quizzes are scheduled just before you'd forget them, so revision takes minutes, not weekends.", anchor: "revision" },
] as const;

export function FeatureGrid() {
  return (
    <section className="bg-background py-20 sm:py-28" id="features">
      <Container>
        <SectionHeading
          eyebrow="Everything in one place"
          title="One workspace from first chapter to final mock."
          description="Stop juggling PDFs, test series and spreadsheets. PrepForge connects planning, practice, testing and revision so each one makes the others smarter."
        />
        <div className="mt-14 grid gap-px overflow-hidden rounded-3xl border border-border bg-border sm:grid-cols-2 lg:grid-cols-3">
          {FEATURES.map((f) => (
            <div key={f.title} className="group bg-surface p-7 transition-colors hover:bg-surface-muted/50">
              <span className="grid h-11 w-11 place-items-center rounded-xl bg-primary-soft text-primary transition-transform group-hover:-translate-y-0.5">
                <f.icon className="h-5 w-5" aria-hidden />
              </span>
              <h3 className="mt-5 text-lg font-semibold tracking-tight">{f.title}</h3>
              <p className="mt-2 text-[15px] leading-relaxed text-muted">{f.text}</p>
            </div>
          ))}
        </div>
      </Container>
    </section>
  );
}

/** Two-column spotlight: AI tutor conversation preview on dark. */
export function TutorSpotlight() {
  return (
    <section className="relative overflow-hidden bg-navy-950 py-20 sm:py-28" id="ai-tutor">
      <div className="absolute right-[-10%] top-1/3 h-[420px] w-[520px] rounded-full bg-[#3559f5]/20 blur-[120px]" />
      <Container className="relative grid items-center gap-14 lg:grid-cols-2">
        <div>
          <SectionHeading
            dark
            center={false}
            eyebrow="AI practice tutor"
            title="A tutor that makes you think before it tells you."
            description="Pick a chapter and difficulty. The tutor generates exam-style questions, nudges you with hints, and explains the method — not just the answer."
          />
          <ul className="mt-8 space-y-4">
            {[
              "Questions calibrated to your current mastery, one notch harder each time you succeed",
              "Three-level hints: concept → approach → first step",
              "Explanations that flag the trap you fell into",
              "Every answer updates your mastery and revision schedule",
            ].map((t) => (
              <li key={t} className="flex gap-3 text-[15px] text-white/75">
                <CheckCircle2 className="mt-0.5 h-5 w-5 shrink-0 text-[#c9f65b]" aria-hidden />
                {t}
              </li>
            ))}
          </ul>
          <LinkButton href="/login?demo=student" className="mt-9" variant="light">
            Try the AI tutor <ArrowRight className="h-4 w-4" />
          </LinkButton>
        </div>
        <div aria-hidden className="rounded-2xl border border-white/10 bg-white/[0.03] p-5 shadow-2xl">
          <div className="flex items-center justify-between border-b border-white/10 pb-3">
            <p className="text-sm font-medium text-white">Definite Integration · Medium</p>
            <span className="rounded-full bg-white/10 px-2 py-0.5 text-[11px] text-white/60">Question 4 of 10</span>
          </div>
          <div className="mt-4 space-y-4 text-sm">
            <div className="flex gap-3">
              <span className="grid h-7 w-7 shrink-0 place-items-center rounded-lg bg-[#3559f5]">
                <BrandMark variant="white" className="h-3.5" />
              </span>
              <div className="rounded-2xl rounded-tl-sm bg-white/[0.06] px-4 py-3 text-white/85">
                Evaluate <span className="font-mono text-white">∫₀^(π/2) sin²x dx</span>
              </div>
            </div>
            <div className="flex justify-end">
              <div className="rounded-2xl rounded-tr-sm bg-[#3559f5] px-4 py-3 text-white">Can I get a hint instead of the answer?</div>
            </div>
            <div className="flex gap-3">
              <span className="grid h-7 w-7 shrink-0 place-items-center rounded-lg bg-[#3559f5]">
                <BrandMark variant="white" className="h-3.5" />
              </span>
              <div className="rounded-2xl rounded-tl-sm bg-white/[0.06] px-4 py-3 text-white/85">
                <p className="mb-1 text-[11px] font-semibold uppercase tracking-wider text-[#c9f65b]">Hint 1 · Concept</p>
                Try the property ∫₀^a f(x) dx = ∫₀^a f(a − x) dx. What does sin²x become when you replace x with π/2 − x?
              </div>
            </div>
            <div className="flex justify-end">
              <div className="rounded-2xl rounded-tr-sm bg-[#3559f5] px-4 py-3 text-white">cos²x — so adding both gives π/2, answer π/4!</div>
            </div>
            <div className="flex items-center gap-2 rounded-xl border border-[#c9f65b]/30 bg-[#c9f65b]/10 px-4 py-2.5 text-[13px] text-[#e4fbb0]">
              <CheckCircle2 className="h-4 w-4 text-[#c9f65b]" /> Correct in 1m 12s · Mastery 42% → 47%
            </div>
          </div>
        </div>
      </Container>
    </section>
  );
}

/* ------------------------------ How it works ------------------------------ */

export function HowItWorks() {
  const steps = [
    { icon: Target, title: "Set your target", text: "Choose your exam, attempt date and daily hours. A 15-question diagnostic maps where you stand." },
    { icon: CalendarClock, title: "Follow your plan", text: "Each morning you get 3–5 focused tasks: learn, practise, revise. The plan adapts every night." },
    { icon: Timer, title: "Test like it's real", text: "Weekly full mocks with the exact marking scheme, followed by a guided mistake review." },
    { icon: Sparkles, title: "Fix what matters", text: "AI ranks weak topics by marks lost and schedules targeted drills until they're strengths." },
  ];
  return (
    <section id="how-it-works" className="scroll-mt-20 bg-surface py-20 sm:py-28">
      <Container>
        <SectionHeading eyebrow="How it works" title="From day one to exam day in four repeatable steps." />
        <ol className="relative mt-16 grid gap-10 md:grid-cols-2 lg:grid-cols-4 lg:gap-6">
          <div aria-hidden className="absolute left-0 right-0 top-6 hidden h-px bg-gradient-to-r from-transparent via-border-strong to-transparent lg:block" />
          {steps.map((s, i) => (
            <li key={s.title} className="relative">
              <div className="flex items-center gap-3">
                <span className="relative grid h-12 w-12 place-items-center rounded-2xl border border-border bg-surface shadow-card">
                  <s.icon className="h-5 w-5 text-primary" aria-hidden />
                </span>
                <span className="text-xs font-semibold text-muted tnum">STEP {String(i + 1).padStart(2, "0")}</span>
              </div>
              <h3 className="mt-5 text-lg font-semibold tracking-tight">{s.title}</h3>
              <p className="mt-2 text-[15px] leading-relaxed text-muted">{s.text}</p>
            </li>
          ))}
        </ol>
      </Container>
    </section>
  );
}

/* ------------------------------ Testimonials ------------------------------ */

const TESTIMONIALS = [
  { quote: "I was stuck around 150 in mocks for two months. The weak-topic list showed calculus was costing me 30+ marks. Six weeks of targeted drills later I crossed 200.", name: "Ritika Menon", meta: "JEE Main 2026 · 98.7 percentile" },
  { quote: "The revision planner is the reason I remembered NCERT lines in the exam hall. Five minutes of flashcards a day instead of panic-reading the night before.", name: "Mohammed Faiz", meta: "NEET UG 2026 · AIR 4,218" },
  { quote: "We moved 400 students from a PDF test series to PrepForge. Teachers finally see which chapters each batch is weak in, before the mock — not after.", name: "Anjali Deshpande", meta: "Academic Head, Vidyapeeth Academy" },
];

export function Testimonials() {
  return (
    <section className="bg-background py-20 sm:py-28">
      <Container>
        <SectionHeading eyebrow="Results" title="Students notice the difference in their next mock." />
        <div className="mt-14 grid gap-5 lg:grid-cols-3">
          {TESTIMONIALS.map((t) => (
            <figure key={t.name} className="flex flex-col rounded-3xl border border-border bg-surface p-7 shadow-card">
              <div className="flex gap-0.5 text-[#e8a30c]" aria-label="5 out of 5 stars">
                {Array.from({ length: 5 }).map((_, i) => (
                  <Star key={i} className="h-4 w-4 fill-current" aria-hidden />
                ))}
              </div>
              <blockquote className="mt-5 flex-1 text-[15px] leading-relaxed text-foreground/85">
                <Quote className="mb-2 h-5 w-5 text-primary/30" aria-hidden />
                {t.quote}
              </blockquote>
              <figcaption className="mt-6 border-t border-border pt-5">
                <p className="text-sm font-semibold">{t.name}</p>
                <p className="mt-0.5 text-xs text-muted">{t.meta}</p>
              </figcaption>
            </figure>
          ))}
        </div>
      </Container>
    </section>
  );
}

/* ---------------------------------- FAQ ---------------------------------- */

export const FAQS = [
  { q: "Which exams does PrepForge AI support?", a: "JEE Main, NEET UG, CAT, GATE (CS), UPSC CSE Prelims and campus placement aptitude tests today. BITSAT and JEE Advanced readiness tests are in beta for Pro users." },
  { q: "Are the questions copied from previous papers?", a: "No. Questions are written by our faculty or generated by AI and then reviewed, and are modelled on the pattern and difficulty of recent papers. Each question shows its source label." },
  { q: "How does the AI decide what I should study next?", a: "It combines your accuracy, speed and recency for every chapter with how heavily that chapter is weighted in your exam. Topics that cost you the most marks — and that you're closest to fixing — are scheduled first." },
  { q: "Can I use PrepForge alongside my coaching institute?", a: "Yes. Most students use it for daily practice and weekly mocks. You can import your coaching timetable into the study plan so tasks never clash." },
  { q: "What happens when my free plan limits run out?", a: "You keep your plan, analytics and history. AI practice resets daily (25 messages on Free) and you can upgrade any time; unused days are prorated." },
  { q: "Do you offer plans for schools and coaching institutes?", a: "Yes — the Institution plan adds batches, teacher dashboards, custom tests and SSO. Contact us for a pilot with up to 100 students free for 30 days." },
];

export function Faq({ items = FAQS }: { items?: typeof FAQS }) {
  return (
    <div className="divide-y divide-border rounded-3xl border border-border bg-surface">
      {items.map((f) => (
        <details key={f.q} className="group px-6 [&_summary::-webkit-details-marker]:hidden">
          <summary className="flex cursor-pointer list-none items-center justify-between gap-4 py-5 text-left text-[15px] font-medium">
            {f.q}
            <ChevronDown className="h-4 w-4 shrink-0 text-muted transition-transform duration-200 group-open:rotate-180" aria-hidden />
          </summary>
          <p className="-mt-1 pb-5 pr-8 text-[15px] leading-relaxed text-muted">{f.a}</p>
        </details>
      ))}
    </div>
  );
}

export function FaqSection() {
  return (
    <section className="bg-surface py-20 sm:py-28" id="faq">
      <Container className="grid gap-12 lg:grid-cols-[1fr_1.6fr]">
        <SectionHeading center={false} eyebrow="FAQ" title="Questions students ask before starting." description="Can't find what you're looking for? Our team replies within one working day." />
        <Faq />
      </Container>
    </section>
  );
}

/* ------------------------------- Final CTA ------------------------------- */

export function FinalCta() {
  return (
    <section className="bg-background px-4 pb-20 sm:px-6 sm:pb-28 lg:px-8">
      <div className="relative mx-auto max-w-7xl overflow-hidden rounded-[28px] bg-navy-950 px-6 py-16 text-center sm:px-12 sm:py-20">
        <div className="bg-grid-dark mask-radial absolute inset-0" />
        <div className="absolute left-1/2 top-0 h-64 w-[640px] -translate-x-1/2 rounded-full bg-[#3559f5]/30 blur-[100px]" />
        <div className="relative">
          <BrandMark variant="lime" className="mx-auto h-9" />
          <h2 className="mx-auto mt-6 max-w-2xl text-3xl font-semibold tracking-tight text-white text-balance sm:text-5xl">Your next mock can be your best one yet.</h2>
          <p className="mx-auto mt-4 max-w-xl text-white/60 sm:text-lg">Take the 15-minute diagnostic and get a personalised plan for the weeks you have left.</p>
          <div className="mt-9 flex flex-col justify-center gap-3 sm:flex-row">
            <LinkButton href="/signup" size="lg">
              Start preparing free <ArrowRight className="h-4 w-4" />
            </LinkButton>
            <LinkButton href="/pricing" size="lg" variant="outline-dark">
              Compare plans
            </LinkButton>
          </div>
          <p className="mt-6 flex items-center justify-center gap-2 text-xs text-white/45">
            <ShieldCheck className="h-4 w-4" aria-hidden /> Your data is never sold or shared with coaching institutes without consent.
          </p>
        </div>
      </div>
    </section>
  );
}

/* ---------------------- Inner-page hero (dark band) ---------------------- */

export function PageHero({ eyebrow, title, description, children }: { eyebrow: string; title: React.ReactNode; description?: React.ReactNode; children?: React.ReactNode }) {
  return (
    <section className="relative isolate overflow-hidden bg-navy-950 pb-16 pt-14 sm:pb-20 sm:pt-20">
      <div className="bg-grid-dark mask-fade-b absolute inset-0 -z-10" />
      <div className="absolute left-1/2 top-[-30%] -z-10 h-[380px] w-[760px] -translate-x-1/2 rounded-full bg-[#3559f5]/20 blur-[110px]" />
      <Container className="text-center">
        <Eyebrow dark>{eyebrow}</Eyebrow>
        <h1 className="mx-auto mt-4 max-w-3xl text-4xl font-semibold tracking-[-0.025em] text-white text-balance sm:text-5xl">{title}</h1>
        {description && <p className="mx-auto mt-5 max-w-2xl text-base leading-relaxed text-white/60 sm:text-lg">{description}</p>}
        {children}
      </Container>
    </section>
  );
}

export function ExamChips({ dark }: { dark?: boolean }) {
  return (
    <ul className="flex flex-wrap justify-center gap-2" aria-label="Supported exams">
      {EXAM_CHIPS.map((e) => (
        <li key={e} className={cn("rounded-full border px-3 py-1 text-sm", dark ? "border-white/10 bg-white/5 text-white/75" : "border-border bg-surface text-muted")}>
          {e}
        </li>
      ))}
    </ul>
  );
}

