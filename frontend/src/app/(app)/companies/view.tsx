"use client";

import Link from "next/link";
import { Badge, Card, EmptyState, LoadState, PageHeader } from "@/components/ui";
import { api } from "@/lib/api";
import { useApi } from "@/lib/use-api";

type Company = { slug: string; name: string; description: string | null; pattern_verified: boolean };

export default function CompaniesPage() {
  const { data, loading, error, reload } = useApi(() => api<Company[]>("/companies"));
  return (
    <>
      <PageHeader
        title="Company preparation"
        description="Practice sets for specific recruiters. Patterns are practice patterns unless marked verified - always check the official careers site."
      />
      <LoadState loading={loading} error={error} onRetry={reload} />
      {data?.length === 0 && <EmptyState title="No companies yet" />}
      <ul className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
        {data?.map((c) => (
          <li key={c.slug}>
            <Link href={`/companies/detail?slug=${encodeURIComponent(c.slug)}`} className="block h-full">
              <Card className="h-full hover:border-primary">
                <div className="flex items-center justify-between">
                  <h2 className="font-semibold">{c.name}</h2>
                  <Badge tone={c.pattern_verified ? "success" : "warning"}>
                    {c.pattern_verified ? "Verified pattern" : "Practice pattern"}
                  </Badge>
                </div>
                <p className="mt-2 text-sm text-muted">{c.description}</p>
              </Card>
            </Link>
          </li>
        ))}
      </ul>
    </>
  );
}
