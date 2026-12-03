import type { Metadata } from "next";
import { Suspense } from "react";
import { StudyPlan } from "@/components/student/study-plan";

export const metadata: Metadata = { title: "Study Plan" };

export default function Page() {
  return (
    <Suspense>
      <StudyPlan />
    </Suspense>
  );
}
