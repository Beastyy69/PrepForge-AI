import type { Metadata } from "next";
import { Suspense } from "react";
import { Analytics } from "@/components/student/analytics";

export const metadata: Metadata = { title: "Performance Analytics" };

export default function Page() {
  return (
    <Suspense>
      <Analytics />
    </Suspense>
  );
}
