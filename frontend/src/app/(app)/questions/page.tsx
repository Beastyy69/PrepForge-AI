import { Suspense } from "react";
import { Spinner } from "@/components/ui";
import { QuestionBank } from "./question-bank";

export default function QuestionsPage() {
  return (
    <Suspense fallback={<Spinner />}>
      <QuestionBank />
    </Suspense>
  );
}
