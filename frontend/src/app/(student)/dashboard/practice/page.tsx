import type { Metadata } from "next";
import { Suspense } from "react";
import { AiPractice } from "@/components/student/ai-practice";

export const metadata: Metadata = { title: "AI Practice" };

export default function Page() {
  return (
    <Suspense>
      <AiPractice />
    </Suspense>
  );
}
