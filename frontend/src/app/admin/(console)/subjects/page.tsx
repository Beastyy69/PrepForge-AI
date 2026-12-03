import type { Metadata } from "next";
import { Suspense } from "react";
import { SubjectsAdmin } from "@/components/admin-workspace/catalog";

export const metadata: Metadata = { title: "Subjects & Topics" };

export default function Page() {
  return (
    <Suspense>
      <SubjectsAdmin />
    </Suspense>
  );
}
