import type { Metadata } from "next";
import { Suspense } from "react";
import { RevisionPlanner } from "@/components/student/revision";

export const metadata: Metadata = { title: "Revision Planner" };

export default function Page() {
  return (
    <Suspense>
      <RevisionPlanner />
    </Suspense>
  );
}
