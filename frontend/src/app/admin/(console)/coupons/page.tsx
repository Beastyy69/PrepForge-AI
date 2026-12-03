import type { Metadata } from "next";
import { Suspense } from "react";
import { CouponsAdmin } from "@/components/admin-workspace/billing";

export const metadata: Metadata = { title: "Coupons" };

export default function Page() {
  return (
    <Suspense>
      <CouponsAdmin />
    </Suspense>
  );
}
