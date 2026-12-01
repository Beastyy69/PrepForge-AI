"use client";

import { QueryPage } from "@/components/layout/query-page";
import { CompanyDetail } from "./company-detail";

// URL: companies/detail?slug=... (static export: no [slug] folder).
export default function Page() {
  return <QueryPage name="slug" backHref="/companies" backLabel="Back to companies" render={(v) => <CompanyDetail slug={v} />} />;
}
