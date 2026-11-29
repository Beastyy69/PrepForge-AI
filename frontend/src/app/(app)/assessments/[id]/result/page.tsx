import { Suspense } from "react";
import { Spinner } from "@/components/ui";
import { AttemptResult } from "./attempt-result";

// Per-user page rendered in the browser after the session check.
export const instant = false;

export default function ResultPage({ params }: PageProps<"/assessments/[id]/result">) {
  return (
    <Suspense fallback={<Spinner />}>
      {params.then(({ id }) => (
        <AttemptResult id={Number(id)} />
      ))}
    </Suspense>
  );
}
