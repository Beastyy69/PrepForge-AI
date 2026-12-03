import { ArrowRight, Boxes, Compass, Gauge, Layers, Lightbulb, Lock, Palette, Scale, Server } from "lucide-react";
import type { Metadata } from "next";
import { GithubIcon } from "@/components/brand/github-icon";
import { Container, FinalCta, PageHero, SectionHeading } from "@/components/marketing/sections";
import { Reveal, Stagger, StaggerItem } from "@/components/motion/reveal";
import { LinkButton } from "@/components/ui";
import { GITHUB_URL, TECH_STACK } from "@/lib/site";

export const metadata: Metadata = {
  title: "About",
  description: "PrepForge AI is a free, open-source placement and interview practice platform built as a portfolio project.",
  alternates: { canonical: "/about" },
};

const PRINCIPLES = [
  { icon: Compass, title: "Practise the real format", text: "Timed sections, company patterns and follow-up questions — not just a list of MCQs." },
  { icon: Scale, title: "Honest content", text: "Questions are AI-generated or paraphrased from public sources with a link — never sold as real past papers." },
  { icon: Lightbulb, title: "Feedback, not verdicts", text: "AI feedback helps you improve. It never claims to predict a hiring outcome." },
  { icon: Lock, title: "Free and private", text: "No ads, no tracking, no payments. Your login uses an httpOnly cookie." },
];

const HIGHLIGHTS = [
  { icon: Layers, title: "Full-stack in one repo", text: "Next.js frontend, FastAPI backend and a separate AI package, deployed together on Render." },
  { icon: Palette, title: "Design tokens & dark mode", text: "Colours and surfaces are driven by CSS tokens, with a no-flash theme script." },
  { icon: Gauge, title: "Static & fast", text: "The frontend builds to static files; /api calls are forwarded to the backend, so no CORS is needed." },
  { icon: Boxes, title: "Question pools & batches", text: "A live 70/30 AI-to-authentic pool that rebuilds itself in the background as questions get used." },
  { icon: Server, title: "Server-side judging & timing", text: "Tests are timed on the server and code runs on Wandbox or Judge0 against hidden tests." },
  { icon: Lock, title: "AI interviewer", text: "LLM follow-ups, vector search with Qdrant, speech-to-text answers and rubric-based reports." },
];

export default function AboutPage() {
  return (
    <>
      <PageHero
        eyebrow="About the project"
        title="A portfolio project built like a real product."
        description="PrepForge AI is a free, open-source placement and interview practice platform. It exists to show end-to-end product work — design, frontend, backend and AI features — in one place."
      />

      <section className="bg-surface py-20 sm:py-24">
        <Container className="grid gap-12 lg:grid-cols-2">
          <SectionHeading center={false} eyebrow="Why it exists" title="Built to learn, and to show the work." />
          <Reveal className="space-y-5 text-[15px] leading-relaxed text-muted" delay={0.1}>
            <p>
              Placement season is a good problem to build around: engineering students face aptitude tests, coding rounds and several interviews, and most
              practice tools cover only one of them.
            </p>
            <p>
              PrepForge AI puts all three rounds in one workspace — a company-style question bank, server-timed tests, coding practice and AI mock interviews —
              with an admin console to review questions and run the AI generators.
            </p>
            <p className="text-foreground">Everything here is free. There are no plans or payments, and it is for practice only.</p>
          </Reveal>
        </Container>
      </section>

      <section className="bg-background py-20 sm:py-24">
        <Container>
          <SectionHeading eyebrow="Principles" title="Ideas behind every screen" />
          <Stagger className="mt-12 grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
            {PRINCIPLES.map((v) => (
              <StaggerItem key={v.title} className="rounded-3xl border border-border bg-surface p-6 shadow-card">
                <v.icon className="h-5 w-5 text-primary" aria-hidden />
                <h3 className="mt-4 font-semibold">{v.title}</h3>
                <p className="mt-1.5 text-sm leading-relaxed text-muted">{v.text}</p>
              </StaggerItem>
            ))}
          </Stagger>
        </Container>
      </section>

      <section className="bg-surface py-20 sm:py-24">
        <Container>
          <SectionHeading eyebrow="Engineering" title="What this project demonstrates" />
          <Stagger className="mt-12 grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
            {HIGHLIGHTS.map((h) => (
              <StaggerItem key={h.title} className="rounded-3xl border border-border p-6">
                <span className="grid h-10 w-10 place-items-center rounded-xl bg-primary-soft text-primary">
                  <h.icon className="h-5 w-5" aria-hidden />
                </span>
                <h3 className="mt-4 font-semibold">{h.title}</h3>
                <p className="mt-1.5 text-sm leading-relaxed text-muted">{h.text}</p>
              </StaggerItem>
            ))}
          </Stagger>
        </Container>
      </section>

      <section id="stack" className="scroll-mt-20 bg-background py-20 sm:py-24">
        <Container>
          <SectionHeading eyebrow="Tech stack" title="Tools used to build it" />
          <Stagger as="ul" className="mx-auto mt-12 grid max-w-4xl grid-cols-2 gap-3 sm:grid-cols-4" gap={0.05}>
            {TECH_STACK.map((t) => (
              <StaggerItem as="li" key={t.name} className="rounded-2xl border border-border bg-surface px-4 py-4 text-center shadow-card">
                <p className="font-semibold tracking-tight">{t.name}</p>
                <p className="mt-0.5 text-xs text-muted">{t.note}</p>
              </StaggerItem>
            ))}
          </Stagger>
          <Reveal className="mt-12 flex flex-col items-start justify-between gap-6 rounded-3xl bg-navy-950 p-8 sm:flex-row sm:items-center sm:p-10">
            <div>
              <h3 className="text-xl font-semibold text-white">The whole codebase is public.</h3>
              <p className="mt-1 text-sm text-white/60">Frontend, backend and AI service — read it, run it locally or fork it.</p>
            </div>
            <LinkButton href={GITHUB_URL} target="_blank" rel="noreferrer" variant="light">
              <GithubIcon className="h-4 w-4" /> Open on GitHub <ArrowRight className="h-4 w-4" />
            </LinkButton>
          </Reveal>
        </Container>
      </section>
      <FinalCta />
    </>
  );
}
