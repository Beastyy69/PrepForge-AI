import { Building2, Clock, LifeBuoy, Mail } from "lucide-react";
import type { Metadata } from "next";
import { Suspense } from "react";
import { ContactForm } from "@/components/marketing/contact-form";
import { Container, PageHero } from "@/components/marketing/sections";
import { Skeleton } from "@/components/ui";

export const metadata: Metadata = {
  title: "Contact",
  description: "Talk to the PrepForge AI team about your preparation, billing, or an Institution plan for your school or coaching centre.",
  alternates: { canonical: "/contact" },
};

const CHANNELS = [
  { icon: LifeBuoy, title: "Student support", text: "Account, billing or a question looks wrong?", value: "support@prepforge.ai" },
  { icon: Building2, title: "Institutions", text: "Pilots for schools and coaching institutes.", value: "partners@prepforge.ai" },
  { icon: Mail, title: "Press & partnerships", text: "Media, content and exam-board partners.", value: "hello@prepforge.ai" },
];

export default function ContactPage() {
  return (
    <>
      <PageHero eyebrow="Contact" title="We're here to help you prepare better." description="Send us a message and a real person from our Pune team will reply within one working day." />
      <section className="bg-background pb-24 pt-14">
        <Container className="grid gap-8 lg:grid-cols-[1fr_1.6fr]">
          <div className="space-y-4">
            {CHANNELS.map((c) => (
              <div key={c.title} className="flex gap-4 rounded-3xl border border-border bg-surface p-5 shadow-card">
                <span className="grid h-10 w-10 shrink-0 place-items-center rounded-xl bg-primary-soft text-primary">
                  <c.icon className="h-5 w-5" aria-hidden />
                </span>
                <div>
                  <h2 className="font-semibold">{c.title}</h2>
                  <p className="mt-0.5 text-sm text-muted">{c.text}</p>
                  <p className="mt-2 text-sm font-medium text-primary">{c.value}</p>
                </div>
              </div>
            ))}
            <p className="flex items-center gap-2 px-1 text-sm text-muted">
              <Clock className="h-4 w-4" aria-hidden /> Mon–Sat, 9:00 AM – 7:00 PM IST
            </p>
          </div>
          <div className="rounded-3xl border border-border bg-surface p-6 shadow-card sm:p-8">
            <h2 className="text-xl font-semibold tracking-tight">Send us a message</h2>
            <p className="mt-1 text-sm text-muted">All fields except phone are required.</p>
            <div className="mt-6">
              <Suspense fallback={<Skeleton className="h-96" />}>
                <ContactForm />
              </Suspense>
            </div>
          </div>
        </Container>
      </section>
    </>
  );
}
