import type { Metadata } from "next";
import { PricingCards } from "@/components/marketing/pricing";
import {
  Container,
  FaqSection,
  FeatureGrid,
  FinalCta,
  Hero,
  HowItWorks,
  SectionHeading,
  Testimonials,
  TrustStrip,
  TutorSpotlight,
} from "@/components/marketing/sections";

export const metadata: Metadata = {
  title: { absolute: "PrepForge AI — AI-powered exam preparation for JEE, NEET, CAT, GATE & UPSC" },
  alternates: { canonical: "/" },
};

export default function HomePage() {
  return (
    <>
      <Hero />
      <TrustStrip />
      <FeatureGrid />
      <TutorSpotlight />
      <HowItWorks />
      <Testimonials />
      <section className="border-t border-border bg-surface py-20 sm:py-28" id="pricing">
        <Container>
          <SectionHeading eyebrow="Pricing" title="Simple plans. Serious results." description="Start free and upgrade when you're ready for unlimited mocks and AI practice." />
          <div className="mt-12">
            <PricingCards />
          </div>
        </Container>
      </section>
      <FaqSection />
      <FinalCta />
    </>
  );
}
