import type { Metadata } from "next";
import { Suspense } from "react";
import { QuestionBankPage } from "@/components/student/question-bank";

export const metadata: Metadata = { title: "Question Bank" };

export default function Page() {
  return (
    <Suspense>
      <QuestionBankPage />
    </Suspense>
  );
}
