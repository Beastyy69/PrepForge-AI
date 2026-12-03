import type { Metadata } from "next";
import { Suspense } from "react";
import { PaymentsAdmin } from "@/components/admin-workspace/billing";

export const metadata: Metadata = { title: "Subscriptions & Payments" };

export default function Page() {
  return (
    <Suspense>
      <PaymentsAdmin />
    </Suspense>
  );
}
