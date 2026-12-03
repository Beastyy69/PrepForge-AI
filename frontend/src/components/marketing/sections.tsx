import {
  ArrowRight,
  BarChart3,
  BookOpen,
  Building2,
  CheckCircle2,
  ChevronDown,
  Code2,
  FileText,
  MessagesSquare,
  Timer,
  UserPlus,
} from "lucide-react";
import { BrandMark } from "@/components/brand/brand-logo";
import { GithubIcon } from "@/components/brand/github-icon";
import { AIGuide } from "@/components/motion/ai-guide";
import { AnimatedBackground } from "@/components/motion/animated-background";
import { FadeIn, Reveal, ScrollTilt, Stagger, StaggerItem, WordsReveal } from "@/components/motion/reveal";
import { LinkButton } from "@/components/ui";
import { GITHUB_URL, TECH_STACK } from "@/lib/site";
import { cn } from "@/lib/utils";
import { DashboardPreview } from "./dashboard-preview";

export const CATEGORY_CHIPS = [
  "Quantitative aptitude",
  "Logical reasoning",
  "Verbal ability",
  "Data interpretation",
  "Programming logic",
  "CS fundamentals",
  "UI/UX design",
  "Technical, HR & behavioural",
];

export function Container({ className, children }: { className?: string; children: React.ReactNode }) {
  return <div className={cn("mx-auto max-w-7xl px-4 sm:px-6 lg:px-8", className)}>{children}</div>;
}

export function Eyebrow({ children, dark }: { children: React.ReactNode; dark?: boolean }) {
  return <p className={cn("text-xs font-semibold uppercase tracking-[0.16em]", dark ? "text-[#c9f65b]" : "text-primary")}>{children}</p>;
}

export function SectionHeading({ eyebrow, title, description, dark, center = true }: { eyebrow?: string; title: React.ReactNode; description?: React.ReactNode; dark?: boolean; center?: boolean }) {
  return (
    <Reveal className={cn("max-w-2xl", center && "mx-auto text-center")}>
      {eyebrow && <Eyebrow dark={dark}>{eyebrow}</Eyebrow>}
      <h2 className={cn("mt-3 text-3xl font-semibold tracking-tight text-balance sm:text-4xl", dark ? "text-white" : "text-foreground")}>{title}</h2>
      {description && <p className={cn("mt-4 text-base leading-relaxed sm:text-lg", dark ? "text-white/60" : "text-muted")}>{description}</p>}
    </Reveal>
  );
}

/* ---------------------------------- Hero ---------------------------------- */

export function Hero() {
  return (
    <section className="relative isolate overflow-hidden bg-navy-950 pb-20 pt-14 sm:pt-20 lg:pb-28">
      <AnimatedBackground />
      <Container>
        <div className="mx-auto max-w-3xl text-center">
          <FadeIn>
            <a
              href={GITHUB_URL}
              target="_blank"
              rel="noreferrer"
              className="group inline-flex items-center gap-2 rounded-full border border-white/10 bg-white/5 py-1 pl-1 pr-3 text-xs text-white/75 backdrop-blur transition-colors hover:border-white/25"
            >
              <span className="rounded-full bg-[#c9f65b] px-2 py-0.5 text-[11px] font-semibold text-[#101116]">Open source</span>
              Free portfolio project — read the code on GitHub
              <ArrowRight className="h-3.5 w-3.5 transition-transform group-hover:translate-x-0.5" aria-hidden />
            </a>
          </FadeIn>
          <h1 className="mt-7 text-[40px] font-semibold leading-[1.05] tracking-[-0.03em] text-white text-balance sm:text-6xl lg:text-[68px]">
            <WordsReveal text="Practise for placements like it’s the real thing." highlight={["real"]} delay={0.15} />
          </h1>
          <FadeIn delay={0.6}>
            <p className="mx-auto mt-6 max-w-2xl text-base leading-relaxed text-white/65 sm:text-lg">
              Company-style question banks, server-timed aptitude tests, coding practice in four languages and AI mock interviews that ask follow-up
              questions — with analytics that show where you lose marks. Free and open source.
            </p>
          </FadeIn>
          <FadeIn delay={0.75} className="mt-9 flex flex-col items-center justify-center gap-3 sm:flex-row">
            <LinkButton href="/register" size="lg" className="w-full sm:w-auto">
              Start practising free <ArrowRight className="h-4 w-4" />
            </LinkButton>
            <LinkButton href={GITHUB_URL} target="_blank" rel="noreferrer" size="lg" variant="outline-dark" className="w-full sm:w-auto">
              <GithubIcon className="h-4 w-4" /> View source
            </LinkButton>
          </FadeIn>
          <FadeIn delay={0.9}>
            <p className="mt-4 text-xs text-white/45">For practice and learning · AI feedback is not a hiring prediction</p>
          </FadeIn>
        </div>
        <FadeIn delay={0.5} y={40}>
          <ScrollTilt className="mx-auto mt-14 max-w-5xl sm:mt-16">
            <DashboardPreview />
          </ScrollTilt>
        </FadeIn>
      </Container>
    </section>
  );
}

/* ------------------------------- Tech stack ------------------------------- */

export function TechStrip() {
  return (
    <section aria-label="Built with" className="border-b border-border bg-surface">
      <Container className="py-10">
        <p className="text-center text-xs font-medium uppercase tracking-[0.14em] text-muted">Built with</p>
        <Stagger as="ul" className="mt-6 grid grid-cols-2 gap-3 sm:grid-cols-4 lg:grid-cols-8" gap={0.05}>
          {TECH_STACK.map((t) => (
            <StaggerItem as="li" key={t.name} className="rounded-2xl border border-border bg-background px-3 py-3 text-center">
              <p className="text-sm font-semibold tracking-tight">{t.name}</p>
              <p className="mt-0.5 text-[11px] text-muted">{t.note}</p>
            </StaggerItem>
          ))}
        </Stagger>
      </Container>
    </section>
  );
}

/* ------------------------------- Features ------------------------------- */

export const FEATURES = [
  { icon: BookOpen, title: "Question bank", text: "Search by category, difficulty, company and topic. Each visit shows a fresh shuffled set with unseen questions first, plus hints and explanations.", anchor: "questions" },
  { icon: Building2, title: "Company prep", text: "Company test patterns with public sources, one-question-at-a-time topic practice, company practice tests and company mock interviews.", anchor: "companies" },
  { icon: Timer, title: "Server-timed assessments", text: "Sectioned aptitude tests timed on the server, with optional negative marking and per-question timing. Templates, company tests or your own drill.", anchor: "assessments" },
  { icon: Code2, title: "Coding practice", text: "100 verified problems in Python, C, C++ and Java. A LeetCode-style editor with editable testcases and around 100 hidden tests per problem.", anchor: "coding" },
  { icon: MessagesSquare, title: "AI mock interviews", text: "Technical, HR, behavioural, managerial and UI/UX interviews that ask follow-ups, accept voice answers and end with a rubric report.", anchor: "interviews" },
  { icon: BarChart3, title: "Progress analytics", text: "Timed-test scores, practice accuracy, weak topics, coding and interview progress — all in one place.", anchor: "analytics" },
] as const;

export function FeatureGrid() {
  return (
    <section className="bg-background py-20 sm:py-28" id="features">
      <Container>
        <SectionHeading
          eyebrow="Everything in one place"
          title="One workspace from aptitude round to final interview."
          description="Practice, timed tests, coding and interviews live together, so every attempt feeds the same progress view."
        />
        <Stagger className="mt-14 grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {FEATURES.map((f) => (
            <StaggerItem key={f.title} className="group relative overflow-hidden rounded-3xl border border-border bg-surface p-7 shadow-card transition-[border-color,box-shadow] hover:border-primary/40 hover:shadow-pop">
              <div aria-hidden className="absolute -right-10 -top-10 h-32 w-32 rounded-full bg-primary/10 opacity-0 blur-2xl transition-opacity duration-500 group-hover:opacity-100" />
              <span className="relative grid h-11 w-11 place-items-center rounded-xl bg-primary-soft text-primary transition-transform duration-300 group-hover:rotate-[-6deg] group-hover:scale-110">
                <f.icon className="h-5 w-5" aria-hidden />
              </span>
              <h3 className="relative mt-5 text-lg font-semibold tracking-tight">{f.title}</h3>
              <p className="relative mt-2 text-[15px] leading-relaxed text-muted">{f.text}</p>
            </StaggerItem>
          ))}
        </Stagger>
      </Container>
    </section>
  );
}

/** Two-column spotlight: AI mock interview preview on dark. */
export function InterviewSpotlight() {
  return (
    <section className="relative isolate overflow-hidden bg-navy-950 py-20 sm:py-28" id="interviews">
      <AnimatedBackground icons={false} intensity={0.7} />
      <Container className="relative grid items-center gap-14 lg:grid-cols-2">
        <div>
          <SectionHeading
            dark
            center={false}
            eyebrow="AI mock interviews"
            title="An interviewer that asks the follow-up."
            description="Pick a company or upload your resume. The AI interviewer asks a question, listens to your answer, then digs deeper — the way a real panel does."
          />
          <Stagger as="ul" className="mt-8 space-y-4">
            {[
              "Resume-based and company-style interviews",
              "Follow-up questions based on what you actually said",
              "Answer by typing or by voice (speech-to-text)",
              "A rubric report at the end, with what to improve",
            ].map((t) => (
              <StaggerItem as="li" key={t} className="flex gap-3 text-[15px] text-white/75">
                <CheckCircle2 className="mt-0.5 h-5 w-5 shrink-0 text-[#c9f65b]" aria-hidden />
                {t}
              </StaggerItem>
            ))}
          </Stagger>
          <Reveal delay={0.2}>
            <LinkButton href="/register" className="mt-9" variant="light">
              Try a mock interview <ArrowRight className="h-4 w-4" />
            </LinkButton>
          </Reveal>
        </div>
        <Stagger className="rounded-2xl border border-white/10 bg-white/[0.03] p-5 shadow-2xl backdrop-blur-sm" gap={0.25}>
          <div className="flex items-center justify-between border-b border-white/10 pb-3">
            <p className="text-sm font-medium text-white">Technical interview · Backend</p>
            <span className="rounded-full bg-white/10 px-2 py-0.5 text-[11px] text-white/60">Example session</span>
          </div>
          <div className="mt-4 space-y-4 text-sm">
            <StaggerItem className="flex gap-3">
              <span className="grid h-7 w-7 shrink-0 place-items-center rounded-lg bg-[#3559f5]">
                <BrandMark variant="white" className="h-3.5" />
              </span>
              <div className="rounded-2xl rounded-tl-sm bg-white/[0.06] px-4 py-3 text-white/85">Your resume mentions a REST API with caching. How did you decide what to cache?</div>
            </StaggerItem>
            <StaggerItem className="flex justify-end">
              <div className="rounded-2xl rounded-tr-sm bg-[#3559f5] px-4 py-3 text-white">I cached the product list in Redis because it was read far more often than it changed.</div>
            </StaggerItem>
            <StaggerItem className="flex gap-3">
              <span className="grid h-7 w-7 shrink-0 place-items-center rounded-lg bg-[#3559f5]">
                <BrandMark variant="white" className="h-3.5" />
              </span>
              <div className="rounded-2xl rounded-tl-sm bg-white/[0.06] px-4 py-3 text-white/85">
                <p className="mb-1 text-[11px] font-semibold uppercase tracking-wider text-[#c9f65b]">Follow-up</p>
                Good. What happens when a product&apos;s price changes — how do you stop users seeing the old price?
              </div>
            </StaggerItem>
            <StaggerItem className="flex justify-end">
              <div className="rounded-2xl rounded-tr-sm bg-[#3559f5] px-4 py-3 text-white">We delete the key on update and set a short TTL as a safety net.</div>
            </StaggerItem>
            <StaggerItem className="flex items-center gap-2 rounded-xl border border-[#c9f65b]/30 bg-[#c9f65b]/10 px-4 py-2.5 text-[13px] text-[#e4fbb0]">
              <CheckCircle2 className="h-4 w-4 text-[#c9f65b]" /> Noted for your report: clear reasoning, mention cache stampede next time
            </StaggerItem>
          </div>
        </Stagger>
      </Container>
    </section>
  );
}

/* ------------------------------ How it works ------------------------------ */

export function HowItWorks() {
  const steps = [
    { icon: UserPlus, title: "Create a free account", text: "Sign up in seconds — no payments, no email codes." },
    { icon: Building2, title: "Pick a company or topic", text: "Practise a company's test pattern or drill a single topic from the bank." },
    { icon: Timer, title: "Test and code under time", text: "Take server-timed aptitude tests and solve coding problems against hidden tests." },
    { icon: MessagesSquare, title: "Interview and improve", text: "Run AI mock interviews, read the report and work on your weak topics." },
  ];
  return (
    <section id="how-it-works" className="scroll-mt-20 bg-surface py-20 sm:py-28">
      <Container>
        <SectionHeading eyebrow="How it works" title="Four steps you repeat until placement day." />
        <Stagger as="ol" className="relative mt-16 grid gap-10 md:grid-cols-2 lg:grid-cols-4 lg:gap-6" gap={0.12}>
          <div aria-hidden className="absolute left-0 right-0 top-6 hidden h-px bg-gradient-to-r from-transparent via-border-strong to-transparent lg:block" />
          {steps.map((s, i) => (
            <StaggerItem as="li" key={s.title} className="relative">
              <div className="flex items-center gap-3">
                <span className="relative grid h-12 w-12 place-items-center rounded-2xl border border-border bg-surface shadow-card">
                  <s.icon className="h-5 w-5 text-primary" aria-hidden />
                </span>
                <span className="text-xs font-semibold text-muted tnum">STEP {String(i + 1).padStart(2, "0")}</span>
              </div>
              <h3 className="mt-5 text-lg font-semibold tracking-tight">{s.title}</h3>
              <p className="mt-2 text-[15px] leading-relaxed text-muted">{s.text}</p>
            </StaggerItem>
          ))}
        </Stagger>
      </Container>
    </section>
  );
}

/* ------------------------------- Guided tour ------------------------------- */

export function GuidedTour() {
  return (
    <section className="bg-background py-20 sm:py-28" id="tour">
      <Container className="grid items-center gap-14 lg:grid-cols-2">
        <div>
          <SectionHeading
            center={false}
            eyebrow="Guided tour"
            title="See a practice session in 20 seconds."
            description="A timed test, an AI interview, the focus check and your analytics — the loop you go through every time you practise."
          />
          <Reveal delay={0.15}>
            <LinkButton href="/features" variant="secondary" className="mt-8">
              See all features <ArrowRight className="h-4 w-4" />
            </LinkButton>
          </Reveal>
        </div>
        <Reveal delay={0.1} className="flex justify-center lg:justify-end">
          <AIGuide />
        </Reveal>
      </Container>
    </section>
  );
}

/* ------------------------------- Categories ------------------------------- */

export function Categories() {
  return (
    <section className="bg-surface py-20 sm:py-28" id="categories">
      <Container>
        <SectionHeading
          eyebrow="What you can practise"
          title="Every round of a campus placement."
          description="Questions are either AI-generated or original paraphrases of publicly documented interview themes with a source link — never presented as real past papers."
        />
        <Reveal delay={0.1} className="mt-10">
          <CategoryChips />
        </Reveal>
        <Stagger className="mt-12 grid gap-5 lg:grid-cols-3" gap={0.12}>
          {[
            { icon: Timer, title: "Aptitude round", text: "Quantitative aptitude, logical reasoning, verbal ability and data interpretation, in timed sections." },
            { icon: Code2, title: "Coding round", text: "Arrays to graphs and DP, in Python, C, C++ or Java, run against hidden tests." },
            { icon: FileText, title: "Interview rounds", text: "Technical, HR, behavioural, managerial and UI/UX interviews — from your resume or a company pattern." },
          ].map((a) => (
            <StaggerItem key={a.title} className="group flex flex-col rounded-3xl border border-border bg-surface p-7 shadow-card transition-[border-color,box-shadow] hover:border-primary/40 hover:shadow-pop">
              <span className="grid h-11 w-11 place-items-center rounded-xl bg-navy-950 text-[#c9f65b] transition-transform duration-300 group-hover:scale-110">
                <a.icon className="h-5 w-5" aria-hidden />
              </span>
              <h3 className="mt-5 text-lg font-semibold tracking-tight">{a.title}</h3>
              <p className="mt-2 flex-1 text-[15px] leading-relaxed text-muted">{a.text}</p>
            </StaggerItem>
          ))}
        </Stagger>
      </Container>
    </section>
  );
}

/* ---------------------------------- FAQ ---------------------------------- */

export const FAQS = [
  { q: "Is PrepForge AI free?", a: "Yes, completely. It's a personal portfolio project — there are no plans, payments or subscriptions anywhere in the app." },
  { q: "Are these real company papers?", a: "No. Questions are practice questions of the same type as publicly documented company tests. Authentic questions are original paraphrases of public interview themes with a source link; the rest are AI-generated. None are presented as real past papers." },
  { q: "Does the AI predict whether I'll get hired?", a: "No. AI feedback is practice feedback to help you improve. It does not predict hiring outcomes." },
  { q: "Which languages can I code in?", a: "Python, C, C++ and Java. Code runs on Wandbox (free) or Judge0 against roughly 100 hidden tests per problem." },
  { q: "Can I answer interview questions by voice?", a: "Yes. Voice answers are converted to text with speech-to-text when the backend has it configured; you can always type instead." },
  { q: "What is it built with?", a: "Next.js 16 and React 19 with TypeScript, Tailwind CSS v4 and Motion on the frontend, Monaco for the code editor, and a Python FastAPI backend with PostgreSQL and Qdrant. The full source is on GitHub." },
];

export function Faq({ items = FAQS }: { items?: typeof FAQS }) {
  return (
    <Stagger className="divide-y divide-border rounded-3xl border border-border bg-surface" gap={0.06}>
      {items.map((f) => (
        <StaggerItem key={f.q}>
          <details className="group px-6 [&_summary::-webkit-details-marker]:hidden">
            <summary className="flex cursor-pointer list-none items-center justify-between gap-4 py-5 text-left text-[15px] font-medium">
              {f.q}
              <ChevronDown className="h-4 w-4 shrink-0 text-muted transition-transform duration-300 group-open:rotate-180" aria-hidden />
            </summary>
            <p className="-mt-1 pb-5 pr-8 text-[15px] leading-relaxed text-muted">{f.a}</p>
          </details>
        </StaggerItem>
      ))}
    </Stagger>
  );
}

export function FaqSection() {
  return (
    <section className="bg-background py-20 sm:py-28" id="faq">
      <Container className="grid gap-12 lg:grid-cols-[1fr_1.6fr]">
        <SectionHeading center={false} eyebrow="FAQ" title="Good questions to ask about this project." />
        <Faq />
      </Container>
    </section>
  );
}

/* ------------------------------- Final CTA ------------------------------- */

export function FinalCta() {
  return (
    <section className="bg-background px-4 pb-20 sm:px-6 sm:pb-28 lg:px-8">
      <Reveal className="relative isolate mx-auto max-w-7xl overflow-hidden rounded-[28px] bg-navy-950 px-6 py-16 text-center sm:px-12 sm:py-20">
        <AnimatedBackground intensity={0.9} />
        <div className="relative">
          <BrandMark variant="lime" className="mx-auto h-9" />
          <h2 className="mx-auto mt-6 max-w-2xl text-3xl font-semibold tracking-tight text-white text-balance sm:text-5xl">Your next placement round starts here.</h2>
          <p className="mx-auto mt-4 max-w-xl text-white/60 sm:text-lg">Create a free account, take a timed aptitude test, or browse the code behind it.</p>
          <div className="mt-9 flex flex-col justify-center gap-3 sm:flex-row">
            <LinkButton href="/register" size="lg">
              Create free account <ArrowRight className="h-4 w-4" />
            </LinkButton>
            <LinkButton href={GITHUB_URL} target="_blank" rel="noreferrer" size="lg" variant="outline-dark">
              <GithubIcon className="h-4 w-4" /> View on GitHub
            </LinkButton>
          </div>
        </div>
      </Reveal>
    </section>
  );
}

/* ---------------------- Inner-page hero (dark band) ---------------------- */

export function PageHero({ eyebrow, title, description, children }: { eyebrow: string; title: string; description?: React.ReactNode; children?: React.ReactNode }) {
  return (
    <section className="relative isolate overflow-hidden bg-navy-950 pb-16 pt-14 sm:pb-20 sm:pt-20">
      <AnimatedBackground intensity={0.8} />
      <Container className="text-center">
        <FadeIn>
          <Eyebrow dark>{eyebrow}</Eyebrow>
        </FadeIn>
        <h1 className="mx-auto mt-4 max-w-3xl text-4xl font-semibold tracking-[-0.025em] text-white text-balance sm:text-5xl">
          <WordsReveal text={title} delay={0.1} />
        </h1>
        {description && (
          <FadeIn delay={0.4}>
            <p className="mx-auto mt-5 max-w-2xl text-base leading-relaxed text-white/60 sm:text-lg">{description}</p>
          </FadeIn>
        )}
        {children && <FadeIn delay={0.55}>{children}</FadeIn>}
      </Container>
    </section>
  );
}

export function CategoryChips({ dark }: { dark?: boolean }) {
  return (
    <ul className="flex flex-wrap justify-center gap-2" aria-label="Practice categories">
      {CATEGORY_CHIPS.map((e) => (
        <li key={e} className={cn("rounded-full border px-3 py-1 text-sm", dark ? "border-white/10 bg-white/5 text-white/75" : "border-border bg-surface text-muted")}>
          {e}
        </li>
      ))}
    </ul>
  );
}
