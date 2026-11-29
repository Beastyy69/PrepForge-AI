import { Suspense } from "react";
import { Spinner } from "@/components/ui";
import { CompanyDetail } from "./company-detail";

// Per-user page rendered in the browser after the session check.
export const instant = false;

export default function CompanyPage({ params }: PageProps<"/companies/[slug]">) {
  return (
    <Suspense fallback={<Spinner />}>
      {params.then(({ slug }) => (
        <CompanyDetail slug={slug} />
      ))}
    </Suspense>
  );
}
