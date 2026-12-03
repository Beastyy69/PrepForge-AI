import type { Metadata } from "next";
import { Suspense } from "react";
import { AiConfigAdmin } from "@/components/admin-workspace/ai-reports";

export const metadata: Metadata = { title: "AI Configuration" };

export default function Page() {
  return (
    <Suspense>
      <AiConfigAdmin />
    </Suspense>
  );
}
