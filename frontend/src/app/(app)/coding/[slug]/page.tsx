import { Suspense } from "react";
import { Spinner } from "@/components/ui";
import { CodingWorkspace } from "./workspace";

// Per-user page rendered in the browser after the session check.
export const instant = false;

export default function CodingProblemPage({ params }: PageProps<"/coding/[slug]">) {
  return (
    <Suspense fallback={<Spinner />}>
      {params.then(({ slug }) => (
        <CodingWorkspace slug={slug} />
      ))}
    </Suspense>
  );
}
