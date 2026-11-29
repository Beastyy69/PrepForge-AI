import { Suspense } from "react";
import { Spinner } from "@/components/ui";
import { InterviewRoom } from "./interview-room";

// Per-user page rendered in the browser after the session check.
export const instant = false;

export default function InterviewPage({ params }: PageProps<"/interviews/[id]">) {
  return (
    <Suspense fallback={<Spinner />}>
      {params.then(({ id }) => (
        <InterviewRoom id={Number(id)} />
      ))}
    </Suspense>
  );
}
