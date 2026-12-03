import type { Metadata } from "next";
import { Suspense } from "react";
import { ExamsAdmin } from "@/components/admin-workspace/catalog";

export const metadata: Metadata = { title: "Exams & Courses" };

export default function Page() {
  return (
    <Suspense>
      <ExamsAdmin />
    </Suspense>
  );
}
