import { Suspense } from "react";
import { Spinner } from "@/components/ui";
import { QuestionBank } from "./question-bank";

// Per-user page rendered in the browser after the session check.
export const instant = false;

export default function QuestionsPage() {
  return (
    <Suspense fallback={<Spinner />}>
      <QuestionBank />
    </Suspense>
  );
}
