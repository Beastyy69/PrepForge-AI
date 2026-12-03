import type { Metadata } from "next";
import { Suspense } from "react";
import { ReportsAdmin } from "@/components/admin-workspace/ai-reports";

export const metadata: Metadata = { title: "Analytics & Reports" };

export default function Page() {
  return (
    <Suspense>
      <ReportsAdmin />
    </Suspense>
  );
}
