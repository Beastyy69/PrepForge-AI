"use client";

import { Check, Minus, Sparkles } from "lucide-react";
import { useState } from "react";
import { LinkButton, SegmentedControl } from "@/components/ui";
import { cn } from "@/lib/utils";

type Billing = "monthly" | "annual";

const PLANS = [
  {
    id: "free",
    name: "Free",
    tagline: "Start building the habit.",
    monthly: 0,
    annual: 0,
    cta: "Start free",
    href: "/signup",
    features: ["Personal study plan", "25 AI tutor messages a day", "2 full mock tests a month", "Question bank: 5,000 questions", "Basic score analytics"],
  },
  {
    id: "pro",
    name: "Pro",
    tagline: "Everything you need to peak on exam day.",
    monthly: 799,
    annual: 499,
    cta: "Start 7-day free trial",
    href: "/signup?plan=pro",
    featured: true,
    features: ["Adaptive plan that reschedules daily", "Unlimited AI practice, hints and explanations", "Unlimited mocks with all-India percentile", "Full question bank: 48,000+ questions", "Weak-topic detection and drills", "Spaced-revision flashcards", "Download mock reports as PDF"],
  },
  {
    id: "institution",
    name: "Institution",
    tagline: "For schools and coaching institutes.",
    monthly: null,
    annual: null,
    cta: "Talk to sales",
    href: "/contact?topic=institution",
    features: ["Everything in Pro for every student", "Batches, teachers and parent views", "Custom tests from your own question bank", "Chapter-wise batch weakness reports", "SSO, roles and audit logs", "Dedicated success manager"],
  },
] as const;

export function PricingCards() {
  const [billing, setBilling] = useState<Billing>("annual");
  return (
    <div>
      <div className="flex flex-col items-center gap-2">
        <SegmentedControl
          label="Billing period"
          value={billing}
          onChange={setBilling}
          options={[
            { value: "monthly", label: "Monthly" },
            { value: "annual", label: "Annual · save 37%" },
          ]}
        />
      </div>
      <div className="mt-10 grid gap-5 lg:grid-cols-3" id="institution">
        {PLANS.map((p) => {
          const price = billing === "annual" ? p.annual : p.monthly;
          const featured = "featured" in p && p.featured;
          return (
            <div
              key={p.id}
              className={cn(
                "relative flex flex-col rounded-3xl border p-7",
                featured ? "border-transparent bg-navy-950 text-white shadow-[0_30px_80px_-30px_rgb(53_89_245/0.6)] ring-1 ring-[#3559f5]/60" : "border-border bg-surface shadow-card",
              )}
            >
              {featured && (
                <span className="absolute -top-3 left-7 inline-flex items-center gap-1 rounded-full bg-[#c9f65b] px-2.5 py-1 text-xs font-semibold text-[#101116]">
                  <Sparkles className="h-3 w-3" aria-hidden /> Most popular
                </span>
              )}
              <h3 className="text-lg font-semibold">{p.name}</h3>
              <p className={cn("mt-1 text-sm", featured ? "text-white/60" : "text-muted")}>{p.tagline}</p>
              <div className="mt-6 flex items-baseline gap-1.5">
                {price === null ? (
                  <span className="text-4xl font-semibold tracking-tight">Custom</span>
                ) : (
                  <>
                    <span className="text-4xl font-semibold tracking-tight tnum">₹{price.toLocaleString("en-IN")}</span>
                    <span className={cn("text-sm", featured ? "text-white/55" : "text-muted")}>/ month</span>
                  </>
                )}
              </div>
              <p className={cn("mt-1 h-5 text-xs", featured ? "text-white/50" : "text-muted")}>
                {price === null ? "Per-student pricing from ₹149/month" : price === 0 ? "Free forever" : billing === "annual" ? `Billed ₹${(price * 12).toLocaleString("en-IN")} yearly` : "Billed monthly, cancel any time"}
              </p>
              <LinkButton href={p.href} className="mt-6 w-full" variant={featured ? "primary" : "secondary"}>
                {p.cta}
              </LinkButton>
              <ul className="mt-7 space-y-3 text-sm">
                {p.features.map((f) => (
                  <li key={f} className="flex gap-2.5">
                    <Check className={cn("mt-0.5 h-4 w-4 shrink-0", featured ? "text-[#c9f65b]" : "text-primary")} aria-hidden />
                    <span className={featured ? "text-white/80" : "text-foreground/80"}>{f}</span>
                  </li>
                ))}
              </ul>
            </div>
          );
        })}
      </div>
    </div>
  );
}

const ROWS: [string, string | boolean, string | boolean, string | boolean][] = [
  ["AI tutor messages", "25 / day", "Unlimited", "Unlimited"],
  ["Full-length mock tests", "2 / month", "Unlimited", "Unlimited + custom"],
  ["Question bank", "5,000", "48,000+", "48,000+ + your own"],
  ["Adaptive study plan", true, true, true],
  ["Weak-topic drills", false, true, true],
  ["Spaced-revision flashcards", "Basic", true, true],
  ["All-India percentile", false, true, true],
  ["Teacher & batch dashboards", false, false, true],
  ["SSO and audit logs", false, false, true],
  ["Support", "Community", "Email, 24h", "Dedicated manager"],
];

export function ComparisonTable() {
  return (
    <div className="overflow-x-auto rounded-3xl border border-border bg-surface">
      <table className="w-full min-w-[640px] text-sm">
        <caption className="sr-only">Plan comparison</caption>
        <thead>
          <tr className="border-b border-border">
            <th scope="col" className="px-6 py-4 text-left font-medium text-muted">
              Feature
            </th>
            {["Free", "Pro", "Institution"].map((h) => (
              <th key={h} scope="col" className={cn("px-6 py-4 text-left font-semibold", h === "Pro" && "text-primary")}>
                {h}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {ROWS.map(([label, ...vals]) => (
            <tr key={label} className="border-b border-border last:border-0">
              <th scope="row" className="px-6 py-3.5 text-left font-normal text-foreground/80">
                {label}
              </th>
              {vals.map((v, i) => (
                <td key={i} className="px-6 py-3.5">
                  {v === true ? (
                    <Check className="h-4 w-4 text-primary" aria-label="Included" />
                  ) : v === false ? (
                    <Minus className="h-4 w-4 text-border-strong" aria-label="Not included" />
                  ) : (
                    <span className="text-foreground/80">{v}</span>
                  )}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
