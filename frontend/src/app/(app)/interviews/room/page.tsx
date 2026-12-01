"use client";

import { QueryPage } from "@/components/layout/query-page";
import { InterviewRoom } from "./interview-room";

// URL: interviews/room?id=... (static export: no [id] folder).
export default function Page() {
  return <QueryPage name="id" numeric backHref="/interviews" backLabel="Back to interviews" render={(v) => <InterviewRoom id={Number(v)} />} />;
}
