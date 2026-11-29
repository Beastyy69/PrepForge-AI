import { Suspense } from "react";
import { Spinner } from "@/components/ui";
import { InterviewReport } from "./interview-report";

// Per-user page rendered in the browser after the session check.
export const instant = false;

export default function ReportPage({ params }: PageProps<"/interviews/[id]/report">) {
  return (
    <Suspense fallback={<Spinner />}>
      {params.then(({ id }) => (
        <InterviewReport id={Number(id)} />
      ))}
    </Suspense>
  );
}
