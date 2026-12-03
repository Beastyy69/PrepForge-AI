import type { Metadata } from "next";
import { Suspense } from "react";
import { ContentAdmin } from "@/components/admin-workspace/tests-content";

export const metadata: Metadata = { title: "Content & Resources" };

export default function Page() {
  return (
    <Suspense>
      <ContentAdmin />
    </Suspense>
  );
}
