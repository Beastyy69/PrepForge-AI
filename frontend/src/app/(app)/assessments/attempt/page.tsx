"use client";

import { QueryPage } from "@/components/layout/query-page";
import { AttemptRunner } from "./attempt-runner";

// URL: assessments/attempt?id=... (static export: no [id] folder).
export default function Page() {
  return <QueryPage name="id" numeric backHref="/assessments" backLabel="Back to assessments" render={(v) => <AttemptRunner id={Number(v)} />} />;
}
