import type { Metadata } from "next";
import { Suspense } from "react";
import { WeakTopics } from "@/components/student/weak-topics";

export const metadata: Metadata = { title: "Weak Topics" };

export default function Page() {
  return (
    <Suspense>
      <WeakTopics />
    </Suspense>
  );
}
