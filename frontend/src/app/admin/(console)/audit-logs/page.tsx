import type { Metadata } from "next";
import { Suspense } from "react";
import { AuditLogsAdmin } from "@/components/admin-workspace/governance";

export const metadata: Metadata = { title: "Audit Logs" };

export default function Page() {
  return (
    <Suspense>
      <AuditLogsAdmin />
    </Suspense>
  );
}
