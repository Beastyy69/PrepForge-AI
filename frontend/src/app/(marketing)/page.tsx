import type { Metadata } from "next";
import { Categories, FaqSection, FeatureGrid, FinalCta, GuidedTour, Hero, HowItWorks, InterviewSpotlight, TechStrip } from "@/components/marketing/sections";

export const metadata: Metadata = {
  title: { absolute: "PrepForge AI — free placement and interview practice" },
  alternates: { canonical: "/" },
};

export default function HomePage() {
  return (
    <>
      <Hero />
      <TechStrip />
      <FeatureGrid />
      <InterviewSpotlight />
      <HowItWorks />
      <GuidedTour />
      <Categories />
      <FaqSection />
      <FinalCta />
    </>
  );
}
