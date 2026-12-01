import Link from "next/link";
import { Features, Hero } from "@/components/layout/landing";
import { Logo } from "@/components/layout/logo";
import { LinkButton } from "@/components/ui";

export default function Landing() {
  return (
    <div className="min-h-screen">
      <header className="sticky top-0 z-30 border-b border-border/60 bg-background/70 backdrop-blur">
        <div className="mx-auto flex max-w-6xl items-center justify-between px-4 py-4">
          <Link href="/" className="text-lg"><Logo markClassName="h-8 w-8" /></Link>
          <nav className="flex gap-2" aria-label="Account">
            <LinkButton href="/login" variant="ghost">Log in</LinkButton>
            <LinkButton href="/register">Get started</LinkButton>
          </nav>
        </div>
      </header>
      <main id="main">
        <Hero />
        <Features />
        <section className="mx-auto mb-16 max-w-6xl px-4">
          <div className="rounded-xl border border-border bg-surface-muted p-5 text-sm text-muted">
            <strong className="text-foreground">Honest by design.</strong> PrepForge AI is a practice tool. AI feedback is
            practice feedback and does not predict hiring outcomes. Questions are original practice content unless marked
            as an official sample, and company patterns are practice patterns, not official test papers.
          </div>
        </section>
      </main>
      <footer className="border-t border-border py-6 text-center text-xs text-muted">
        <Logo className="align-middle" markClassName="h-4 w-4" /> · <Link href="/login" className="underline">Log in</Link>
      </footer>
    </div>
  );
}
