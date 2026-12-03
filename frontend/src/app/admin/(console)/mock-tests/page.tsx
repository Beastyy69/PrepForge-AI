import type { Metadata } from "next";
import { Suspense } from "react";
import { MockTestsAdmin } from "@/components/admin-workspace/tests-content";

export const metadata: Metadata = { title: "Mock Tests" };

export default function Page() {
  return (
    <Suspense>
      <MockTestsAdmin />
    </Suspense>
  );
}
