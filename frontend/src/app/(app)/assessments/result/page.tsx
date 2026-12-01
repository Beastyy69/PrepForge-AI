"use client";

import { QueryPage } from "@/components/layout/query-page";
import { AttemptResult } from "./attempt-result";

// URL: assessments/result?id=... (static export: no [id] folder).
export default function Page() {
  return <QueryPage name="id" numeric backHref="/assessments" backLabel="Back to assessments" render={(v) => <AttemptResult id={Number(v)} />} />;
}
