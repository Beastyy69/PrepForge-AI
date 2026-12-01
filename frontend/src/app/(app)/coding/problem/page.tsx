"use client";

import { QueryPage } from "@/components/layout/query-page";
import { CodingWorkspace } from "./workspace";

// URL: coding/problem?slug=... (static export: no [slug] folder).
export default function Page() {
  return <QueryPage name="slug" backHref="/coding" backLabel="Back to coding" render={(v) => <CodingWorkspace slug={v} />} />;
}
