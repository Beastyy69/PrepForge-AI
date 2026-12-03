import type { Metadata } from "next";
import { ComparisonTable, PricingCards } from "@/components/marketing/pricing";
import { Container, Faq, FinalCta, PageHero, SectionHeading } from "@/components/marketing/sections";

export const metadata: Metadata = {
  title: "Pricing",
  description: "Free, Pro and Institution plans for AI-powered exam preparation. Start free, upgrade for unlimited mocks and AI practice.",
  alternates: { canonical: "/pricing" },
};

const PRICING_FAQ = [
  { q: "Is there really a free plan?", a: "Yes. The Free plan includes a personal study plan, 25 AI tutor messages a day, two full mocks a month and 5,000 questions — with no time limit." },
  { q: "How does the 7-day Pro trial work?", a: "You get every Pro feature for 7 days. We remind you two days before the trial ends, and you can cancel from Settings in one click." },
  { q: "Can I pay with UPI?", a: "Yes — UPI, cards, net banking and EMI on annual plans. GST invoices are available for every payment." },
  { q: "Do you offer refunds?", a: "Annual plans can be refunded in full within 14 days of purchase. Monthly plans can be cancelled any time and stay active until the period ends." },
];

export default function PricingPage() {
  return (
    <>
      <PageHero eyebrow="Pricing" title="Invest in the months that decide your rank." description="Every plan includes your personal study plan. Upgrade for unlimited AI practice, mocks and weak-topic drills." />
      <section className="pb-20 pt-14">
        <Container>
          <div>
            <PricingCards />
          </div>
        </Container>
      </section>
      <section className="bg-surface py-20">
        <Container>
          <SectionHeading eyebrow="Compare" title="What's included in each plan" />
          <div className="mt-10">
            <ComparisonTable />
          </div>
        </Container>
      </section>
      <section className="bg-background py-20">
        <Container className="max-w-3xl">
          <SectionHeading eyebrow="Billing FAQ" title="Questions about plans and payments" />
          <div className="mt-10">
            <Faq items={PRICING_FAQ} />
          </div>
        </Container>
      </section>
      <FinalCta />
    </>
  );
}
