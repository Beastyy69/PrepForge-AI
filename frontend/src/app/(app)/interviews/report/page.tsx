"use client";

import { QueryPage } from "@/components/layout/query-page";
import { InterviewReport } from "./interview-report";

// URL: interviews/report?id=... (static export: no [id] folder).
export default function Page() {
  return <QueryPage name="id" numeric backHref="/interviews" backLabel="Back to interviews" render={(v) => <InterviewReport id={Number(v)} />} />;
}
