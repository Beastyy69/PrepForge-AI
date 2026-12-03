import type { Metadata } from "next";
import { Suspense } from "react";
import { QuestionsAdmin } from "@/components/admin-workspace/questions";

export const metadata: Metadata = { title: "Question Bank" };

export default function Page() {
  return (
    <Suspense>
      <QuestionsAdmin />
    </Suspense>
  );
}
