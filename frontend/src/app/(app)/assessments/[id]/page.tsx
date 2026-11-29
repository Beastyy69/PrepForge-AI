import { Suspense } from "react";
import { Spinner } from "@/components/ui";
import { AttemptRunner } from "./attempt-runner";

// Per-user page rendered in the browser after the session check.
export const instant = false;

export default function AttemptPage({ params }: PageProps<"/assessments/[id]">) {
  return (
    <Suspense fallback={<Spinner />}>
      {params.then(({ id }) => (
        <AttemptRunner id={Number(id)} />
      ))}
    </Suspense>
  );
}
