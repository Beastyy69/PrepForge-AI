"use client";

// Static export (Render Static Site) me /assessments/57 jaise pages pehle se ban nahi sakte (ID build ke baad
// banti hai). Isliye ID URL query me aati hai: /assessments/attempt?id=57. Yeh helper wahi ID padhta hai.

import { useSearchParams } from "next/navigation";
import { Suspense } from "react";
import { EmptyState, LinkButton, Spinner } from "@/components/ui";

function Inner({ name, numeric, backHref, backLabel, render }: QueryPageProps) {
  const raw = useSearchParams().get(name)?.trim() ?? "";
  const valid = raw !== "" && (!numeric || /^\d+$/.test(raw));
  if (!valid)
    return (
      <EmptyState title="This link is missing or broken">
        <LinkButton href={backHref} size="sm" className="mt-3">{backLabel}</LinkButton>
      </EmptyState>
    );
  return <>{render(raw)}</>;
}

type QueryPageProps = {
  name: string;
  numeric?: boolean;
  backHref: string;
  backLabel: string;
  render: (value: string) => React.ReactNode;
};

/** Page whose id/slug comes from `?name=` in the URL (works in a fully static build). */
export function QueryPage(props: QueryPageProps) {
  return (
    <Suspense fallback={<Spinner />}>
      <Inner {...props} />
    </Suspense>
  );
}
