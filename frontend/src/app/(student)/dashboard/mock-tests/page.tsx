import type { Metadata } from "next";
import { Suspense } from "react";
import { MockTests } from "@/components/student/mock-tests";

export const metadata: Metadata = { title: "Mock Tests" };

export default function Page() {
  return (
    <Suspense>
      <MockTests />
    </Suspense>
  );
}
