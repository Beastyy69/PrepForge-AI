"use client";

// Landing page ke animated hisse (Motion): hero text stagger + features scroll reveal.

import { ArrowRight, BarChart3, Building2, Code2, FileText, MessagesSquare, ShieldCheck, Timer } from "lucide-react";
import { motion, type Variants } from "motion/react";
import { AIGuide } from "@/components/motion/ai-guide";
import { AnimatedBackground } from "@/components/motion/animated-background";
import { CinematicBackground } from "@/components/motion/cinematic-background";
import { LinkButton } from "@/components/ui";

const ease = [0.22, 1, 0.36, 1] as const;

// Parent ke andar bachche ek-ek karke aate hain (stagger)
const container: Variants = { hidden: {}, show: { transition: { staggerChildren: 0.09, delayChildren: 0.05 } } };
const item: Variants = {
  hidden: { opacity: 0, y: 18 },
  show: { opacity: 1, y: 0, transition: { duration: 0.55, ease } },
};

export function Hero() {
  return (
    <section className="relative isolate overflow-hidden">
      <CinematicBackground />
      <AnimatedBackground />
      <div className="mx-auto grid max-w-6xl items-center gap-12 px-4 pt-16 pb-24 sm:pt-24 sm:pb-28 lg:grid-cols-[1.1fr_1fr]">
        <motion.div variants={container} initial="hidden" animate="show">
          <motion.p
            variants={item}
            className="inline-flex items-center gap-2 rounded-full border border-border bg-surface/70 px-3 py-1 text-xs font-medium text-primary backdrop-blur"
          >
            <span className="inline-flex h-2 w-2 rounded-full bg-primary" aria-hidden />
            Placement preparation for engineering students
          </motion.p>
          <motion.h1 variants={item} className="mt-5 text-4xl font-semibold tracking-tight sm:text-5xl lg:text-[3.4rem] lg:leading-[1.08]">
            Practise aptitude, coding and{" "}
            <span className="text-primary">AI interviews</span>{" "}
            in one place.
          </motion.h1>
          <motion.p variants={item} className="mt-5 max-w-xl text-lg text-muted">
            Timed tests with honest scoring, interviews that follow up on what you say, and a clear picture of what to
            study next.
          </motion.p>
          <motion.div variants={item} className="mt-8 flex flex-wrap gap-3">
            <LinkButton href="/register" size="lg" className="group">
              Create a free account
              <ArrowRight className="h-4 w-4 transition-transform group-hover:translate-x-0.5" aria-hidden />
            </LinkButton>
            <LinkButton href="/login" variant="secondary" size="lg">I already have an account</LinkButton>
          </motion.div>
          <motion.ul variants={item} className="mt-8 flex flex-wrap gap-x-6 gap-y-2 text-sm text-muted">
            {["Server-enforced timers", "Original practice questions", "Camera stays on your device"].map((t) => (
              <li key={t} className="flex items-center gap-1.5">
                <ShieldCheck className="h-4 w-4 text-success" aria-hidden /> {t}
              </li>
            ))}
          </motion.ul>
        </motion.div>
        <div className="flex justify-center lg:justify-end">
          <AIGuide />
        </div>
      </div>
    </section>
  );
}

const FEATURES = [
  { icon: Timer, title: "Timed assessments", text: "Aptitude, reasoning, verbal and CS sections with server-enforced timers and negative marking." },
  { icon: Building2, title: "Company practice", text: "Practice sets for TCS, Infosys and Accenture, clearly labelled as practice patterns." },
  { icon: MessagesSquare, title: "Mock interviews", text: "Text, voice or video-call style, with follow-ups and rubric-based practice feedback." },
  { icon: FileText, title: "Resume-based questions", text: "Upload your resume and practise questions about your own projects and skills." },
  { icon: Code2, title: "Coding workspace", text: "Python, C, C++ and Java in an editor, run in an isolated sandbox when configured." },
  { icon: BarChart3, title: "Progress analytics", text: "Topic accuracy, weak areas and history, with objective scores kept separate from AI feedback." },
];

export function Features() {
  return (
    <section aria-labelledby="features" className="mx-auto max-w-6xl px-4 pb-16">
      <motion.h2
        id="features"
        className="text-center text-2xl font-semibold tracking-tight sm:text-3xl"
        initial={{ opacity: 0, y: 16 }}
        whileInView={{ opacity: 1, y: 0 }}
        viewport={{ once: true, margin: "-80px" }}
        transition={{ duration: 0.5, ease }}
      >
        Everything you need for placement season
      </motion.h2>
      <motion.ul
        className="mt-10 grid gap-4 sm:grid-cols-2 lg:grid-cols-3"
        variants={container}
        initial="hidden"
        whileInView="show"
        viewport={{ once: true, margin: "-80px" }}
      >
        {FEATURES.map(({ icon: Icon, title, text }) => (
          <motion.li
            key={title}
            variants={item}
            whileHover={{ y: -4 }}
            transition={{ type: "spring", stiffness: 300, damping: 22 }}
            className="group rounded-xl border border-border bg-surface p-5 transition-shadow hover:shadow-md"
          >
            <span className="flex h-10 w-10 items-center justify-center rounded-lg bg-primary-soft text-primary transition-colors group-hover:bg-primary group-hover:text-primary-foreground">
              <Icon className="h-5 w-5" aria-hidden />
            </span>
            <h3 className="mt-4 font-semibold">{title}</h3>
            <p className="mt-1 text-sm text-muted">{text}</p>
          </motion.li>
        ))}
      </motion.ul>
    </section>
  );
}
