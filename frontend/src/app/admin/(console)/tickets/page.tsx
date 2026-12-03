import type { Metadata } from "next";
import { Suspense } from "react";
import { TicketsAdmin } from "@/components/admin-workspace/support";

export const metadata: Metadata = { title: "Support Tickets" };

export default function Page() {
  return (
    <Suspense>
      <TicketsAdmin />
    </Suspense>
  );
}
