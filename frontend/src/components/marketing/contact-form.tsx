"use client";

import { CheckCircle2 } from "lucide-react";
import { useSearchParams } from "next/navigation";
import { useState } from "react";
import { Button, Field, Input, Select, Textarea } from "@/components/ui";

type Errors = Partial<Record<"name" | "email" | "message", string>>;

export function ContactForm() {
  const params = useSearchParams();
  const [topic, setTopic] = useState(params.get("topic") === "institution" ? "Institution plan" : "General question");
  const [errors, setErrors] = useState<Errors>({});
  const [busy, setBusy] = useState(false);
  const [sent, setSent] = useState<string | null>(null);

  function onSubmit(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const form = new FormData(e.currentTarget);
    const name = String(form.get("name") ?? "").trim();
    const email = String(form.get("email") ?? "").trim();
    const message = String(form.get("message") ?? "").trim();
    const next: Errors = {};
    if (name.length < 2) next.name = "Please enter your name.";
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) next.email = "Enter a valid email address.";
    if (message.length < 20) next.message = "Tell us a little more (at least 20 characters).";
    setErrors(next);
    if (Object.keys(next).length) {
      const first = Object.keys(next)[0];
      (e.currentTarget.elements.namedItem(first) as HTMLElement | null)?.focus();
      return;
    }
    setBusy(true);
    // Mock submission: replace with a POST to the support API.
    window.setTimeout(() => {
      setBusy(false);
      setSent(name.split(" ")[0]);
    }, 900);
  }

  if (sent)
    return (
      <div className="fade-in flex flex-col items-center py-10 text-center" role="status">
        <span className="grid h-12 w-12 place-items-center rounded-full bg-success-soft text-success">
          <CheckCircle2 className="h-6 w-6" />
        </span>
        <h3 className="mt-4 text-lg font-semibold">Thanks, {sent} — message received.</h3>
        <p className="mt-1 max-w-sm text-sm text-muted">We reply within one working day. A copy of your message is on its way to your inbox.</p>
        <Button variant="secondary" className="mt-6" onClick={() => setSent(null)}>
          Send another message
        </Button>
      </div>
    );

  return (
    <form onSubmit={onSubmit} noValidate className="space-y-5">
      <div className="grid gap-5 sm:grid-cols-2">
        <Field label="Full name" htmlFor="name">
          <Input id="name" name="name" autoComplete="name" aria-invalid={!!errors.name} aria-describedby={errors.name ? "name-err" : undefined} />
          {errors.name && <p id="name-err" className="text-xs text-danger">{errors.name}</p>}
        </Field>
        <Field label="Email" htmlFor="email">
          <Input id="email" name="email" type="email" autoComplete="email" aria-invalid={!!errors.email} aria-describedby={errors.email ? "email-err" : undefined} />
          {errors.email && <p id="email-err" className="text-xs text-danger">{errors.email}</p>}
        </Field>
      </div>
      <div className="grid gap-5 sm:grid-cols-2">
        <Field label="Topic" htmlFor="topic">
          <Select id="topic" name="topic" value={topic} onChange={(e) => setTopic(e.target.value)}>
            <option>General question</option>
            <option>Institution plan</option>
            <option>Billing</option>
            <option>Technical support</option>
            <option>Partnerships & media</option>
          </Select>
        </Field>
        <Field label="Phone (optional)" htmlFor="phone">
          <Input id="phone" name="phone" type="tel" autoComplete="tel" placeholder="+91" />
        </Field>
      </div>
      {topic === "Institution plan" && (
        <div className="fade-in grid gap-5 sm:grid-cols-2">
          <Field label="Institute name" htmlFor="org">
            <Input id="org" name="org" autoComplete="organization" />
          </Field>
          <Field label="Number of students" htmlFor="size">
            <Select id="size" name="size" defaultValue="100–500">
              <option>Under 100</option>
              <option>100–500</option>
              <option>500–2,000</option>
              <option>2,000+</option>
            </Select>
          </Field>
        </div>
      )}
      <Field label="How can we help?" htmlFor="message">
        <Textarea id="message" name="message" rows={5} aria-invalid={!!errors.message} aria-describedby={errors.message ? "message-err" : undefined} />
        {errors.message && <p id="message-err" className="text-xs text-danger">{errors.message}</p>}
      </Field>
      <Button type="submit" size="lg" loading={busy} className="w-full sm:w-auto">
        Send message
      </Button>
    </form>
  );
}
