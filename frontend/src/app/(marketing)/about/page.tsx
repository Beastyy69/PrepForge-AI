import { ArrowRight, Compass, HeartHandshake, Lightbulb, Scale } from "lucide-react";
import type { Metadata } from "next";
import { Container, FinalCta, PageHero, SectionHeading } from "@/components/marketing/sections";
import { Avatar, LinkButton } from "@/components/ui";

export const metadata: Metadata = {
  title: "About",
  description: "PrepForge AI is built by educators and engineers from Pune on a simple idea: every student deserves a coach that knows exactly what to study next.",
  alternates: { canonical: "/about" },
};

const VALUES = [
  { icon: Compass, title: "Clarity over volume", text: "More questions isn't better. The right 40 questions today beat 400 random ones." },
  { icon: Scale, title: "Honest feedback", text: "We show real percentiles and say plainly when you're not on track — with a way forward." },
  { icon: Lightbulb, title: "Teachers + AI", text: "AI drafts and personalises; experienced faculty review what reaches students." },
  { icon: HeartHandshake, title: "Calm, not anxious", text: "Streaks and reminders exist to build habits, never to shame or overwhelm." },
];

const TEAM = [
  { name: "Nikhil Deshmukh", role: "Co-founder & CEO", bio: "Former JEE faculty; taught 6,000+ students in Pune and Kota." },
  { name: "Priya Raman", role: "Co-founder & CTO", bio: "Built adaptive-learning systems for 8 years; IIT Madras alumna." },
  { name: "Dr. Kavita Rao", role: "Head of Academics", bio: "PhD Physics; leads a 40-member faculty review team." },
  { name: "Arvind Kulkarni", role: "Head of AI", bio: "Works on question generation, difficulty calibration and safety." },
];

export default function AboutPage() {
  return (
    <>
      <PageHero
        eyebrow="About PrepForge AI"
        title="Every student deserves a coach who knows what to study next."
        description="We started PrepForge in 2024 after watching talented students lose months to unfocused preparation. Today 58,000+ learners use it to turn effort into marks."
      />
      <section className="bg-surface py-20 sm:py-24">
        <Container className="grid gap-12 lg:grid-cols-2">
          <SectionHeading center={false} eyebrow="Our story" title="Built in classrooms, not boardrooms." />
          <div className="space-y-5 text-[15px] leading-relaxed text-muted">
            <p>
              Our founders spent a decade teaching in coaching institutes. The same pattern repeated every year: students worked incredibly hard, yet most of
              that effort went into chapters they were already good at, while two or three weak topics quietly cost them a rank.
            </p>
            <p>
              PrepForge AI was built to close that gap. It reads every answer, every second spent and every mock, then turns it into a short, specific plan for
              tomorrow. Faculty review the questions; AI makes the plan personal.
            </p>
            <p className="text-foreground">We measure ourselves by one number: marks gained between a student&apos;s first and latest mock.</p>
          </div>
        </Container>
      </section>
      <section className="bg-background py-20 sm:py-24">
        <Container>
          <SectionHeading eyebrow="What we value" title="Principles behind every feature" />
          <div className="mt-12 grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
            {VALUES.map((v) => (
              <div key={v.title} className="rounded-3xl border border-border bg-surface p-6 shadow-card">
                <v.icon className="h-5 w-5 text-primary" aria-hidden />
                <h3 className="mt-4 font-semibold">{v.title}</h3>
                <p className="mt-1.5 text-sm leading-relaxed text-muted">{v.text}</p>
              </div>
            ))}
          </div>
        </Container>
      </section>
      <section className="bg-surface py-20 sm:py-24">
        <Container>
          <SectionHeading eyebrow="Team" title="The people building PrepForge" />
          <ul className="mt-12 grid gap-5 sm:grid-cols-2 lg:grid-cols-4">
            {TEAM.map((t) => (
              <li key={t.name} className="rounded-3xl border border-border p-6">
                <Avatar name={t.name} className="h-12 w-12 text-sm" />
                <p className="mt-4 font-semibold">{t.name}</p>
                <p className="text-sm text-primary">{t.role}</p>
                <p className="mt-2 text-sm leading-relaxed text-muted">{t.bio}</p>
              </li>
            ))}
          </ul>
          <div id="careers" className="mt-16 flex scroll-mt-24 flex-col items-start justify-between gap-6 rounded-3xl bg-navy-950 p-8 sm:flex-row sm:items-center sm:p-10">
            <div>
              <h3 className="text-xl font-semibold text-white">We&apos;re hiring educators and engineers.</h3>
              <p className="mt-1 text-sm text-white/60">Open roles in Pune and remote across India: Physics faculty, ML engineer, product designer.</p>
            </div>
            <LinkButton href="/contact?topic=careers" variant="light">
              Get in touch <ArrowRight className="h-4 w-4" />
            </LinkButton>
          </div>
        </Container>
      </section>
      <FinalCta />
    </>
  );
}
