import { ArrowRight, Bell, CheckCircle2, Clock, FileText, Flag, Layers, Mic, ShieldCheck, Shuffle, Smartphone, Sparkles } from "lucide-react";
import type { Metadata } from "next";
import { CategoryChips, Container, FEATURES, FinalCta, PageHero, SectionHeading } from "@/components/marketing/sections";
import { LinkButton } from "@/components/ui";
import { cn } from "@/lib/utils";

export const metadata: Metadata = {
  title: "Features",
  description:
    "Company-style question banks, server-timed aptitude tests, coding practice in Python, C, C++ and Java, AI mock interviews with follow-ups, resume review and progress analytics.",
  alternates: { canonical: "/features" },
};

const DEEP_DIVES = [
  {
    id: "assessments",
    eyebrow: "Assessments",
    title: "Aptitude tests timed like the real round.",
    text: "Sectioned tests are timed on the server, so a refresh never pauses the clock. Use template tests, a company's pattern, or build your own drill by category and topic.",
    points: ["Sections with their own time limits", "Optional negative marking", "Per-question timing in the result"],
    visual: "test",
  },
  {
    id: "coding",
    eyebrow: "Coding",
    title: "A real editor, real hidden tests.",
    text: "100 verified problems — 50 well-known classics and 50 AI-written originals. Write in Python, C, C++ or Java, edit the sample testcases, then submit against around 100 hidden tests.",
    points: ["Monaco editor with language switching", "Editable testcases before you submit", "Runs on Wandbox (free) or Judge0"],
    visual: "code",
  },
  {
    id: "analytics",
    eyebrow: "Analytics",
    title: "Know where every mark went.",
    text: "Timed-test scores, practice accuracy from the bank and topic practice, weak topics, and your coding and interview progress — in one view.",
    points: ["Score trend across timed tests", "Accuracy by category and topic", "Weak topics ranked by accuracy"],
    visual: "analytics",
  },
] as const;

function Visual({ kind }: { kind: (typeof DEEP_DIVES)[number]["visual"] }) {
  if (kind === "test")
    return (
      <div className="rounded-xl border border-border bg-surface p-4">
        <div className="flex items-center justify-between text-sm">
          <span className="font-medium">Quantitative aptitude · Section 1</span>
          <span className="flex items-center gap-1 rounded-md bg-primary-soft px-2 py-0.5 font-mono text-xs text-primary">
            <Clock className="h-3 w-3" /> 00:18:42
          </span>
        </div>
        <div className="mt-4 grid grid-cols-6 gap-1.5 sm:grid-cols-10">
          {Array.from({ length: 20 }).map((_, i) => {
            const s = i < 9 ? "answered" : i === 9 ? "current" : i % 6 === 1 ? "skipped" : "none";
            return (
              <span
                key={i}
                className={cn(
                  "grid h-7 place-items-center rounded-md text-[11px] font-medium tnum",
                  s === "answered" && "bg-success text-white",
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
        <p className="mt-4 rounded-lg bg-surface-muted p-3 text-sm">
          A pipe fills a tank in 12 hours and another empties it in 18 hours. If both are opened together, how long will the tank take to fill?
        </p>
      </div>
    );
  if (kind === "code")
    return (
      <div className="overflow-hidden rounded-xl border border-border bg-[#0f1220] font-mono text-[12.5px] leading-relaxed text-white/85">
        <div className="flex items-center justify-between border-b border-white/10 px-4 py-2 text-[11px] text-white/50">
          <span>two_sum.py</span>
          <span className="rounded bg-white/10 px-1.5 py-0.5">Python 3</span>
        </div>
        <pre className="overflow-x-auto p-4">
          <code>
            <span className="text-[#8aa2ff]">def</span> two_sum(nums, target):{"\n"}
            {"    "}seen = {"{}"}
            {"\n"}
            {"    "}
            <span className="text-[#8aa2ff]">for</span> i, x <span className="text-[#8aa2ff]">in</span> enumerate(nums):{"\n"}
            {"        "}
            <span className="text-[#8aa2ff]">if</span> target - x <span className="text-[#8aa2ff]">in</span> seen:{"\n"}
            {"            "}
            <span className="text-[#8aa2ff]">return</span> [seen[target - x], i]{"\n"}
            {"        "}seen[x] = i
          </code>
        </pre>
        <div className="flex items-center gap-2 border-t border-white/10 px-4 py-2.5 text-[12px] text-[#c9f65b]">
          <CheckCircle2 className="h-4 w-4" /> Accepted on all hidden tests
        </div>
      </div>
    );
  return (
    <div className="rounded-xl border border-border bg-surface p-4">
      <p className="text-sm font-medium">Accuracy by category</p>
      {[
        ["Logical reasoning", 72],
        ["Verbal ability", 68],
        ["Quantitative aptitude", 54],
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
        Example: <strong>Time and work</strong> is your weakest topic — practise it from the question bank before the next timed test.
      </p>
    </div>
  );
}

const MORE = [
  { icon: Shuffle, title: "Fresh sets every visit", text: "The bank shows unseen questions first and reshuffles each time, so you don't memorise the order." },
  { icon: Sparkles, title: "Maths variants", text: "Maths-topic practice builds a new variant with new numbers each time from a code template." },
  { icon: Mic, title: "Voice answers", text: "Answer interview questions by voice with speech-to-text, or type if you prefer." },
  { icon: FileText, title: "Resume-based interviews", text: "Upload your resume and the interviewer asks about your own projects." },
  { icon: Flag, title: "Report a wrong answer", text: "Flag a question you think is wrong — it goes to the admin review queue." },
  { icon: Bell, title: "Notifications", text: "Get told when a corrected answer updates your past scores." },
  { icon: Layers, title: "Admin tools", text: "Question review, AI generators, question and interview pools, companies and users." },
  { icon: Smartphone, title: "Responsive", text: "Every screen works on phones, tablets and desktops, in light and dark mode." },
  { icon: ShieldCheck, title: "Honest by design", text: "Sources are linked, AI questions are labelled, and nothing is sold as a real past paper." },
];

export default function FeaturesPage() {
  return (
    <>
      <PageHero
        eyebrow="Features"
        title="Everything you need for placement season."
        description="Practise each round — aptitude, coding and interviews — in one place, and see exactly where you need to improve."
      >
        <div className="mt-8">
          <CategoryChips dark />
        </div>
      </PageHero>

      <section className="bg-background py-20">
        <Container>
          <div className="grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
            {FEATURES.map((f) => (
              <a
                key={f.title}
                href={`#${f.anchor}`}
                id={DEEP_DIVES.some((d) => d.id === f.anchor) ? undefined : f.anchor}
                className="group scroll-mt-24 rounded-3xl border border-border bg-surface p-6 shadow-card transition-[border-color,transform] hover:-translate-y-0.5 hover:border-primary/40"
              >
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
          <div className="mt-12 grid gap-x-8 gap-y-10 sm:grid-cols-2 lg:grid-cols-3">
            {MORE.map((m) => (
              <div key={m.title}>
                <m.icon className="h-5 w-5 text-primary" aria-hidden />
                <h3 className="mt-3 font-semibold">{m.title}</h3>
                <p className="mt-1 text-sm leading-relaxed text-muted">{m.text}</p>
              </div>
            ))}
          </div>
          <div className="mt-14 flex justify-center">
            <LinkButton href="/register" size="lg">
              Start practising free <ArrowRight className="h-4 w-4" />
            </LinkButton>
          </div>
        </Container>
      </section>
      <FinalCta />
    </>
  );
}
