import type { Metadata } from "next";
import { Suspense } from "react";
import { RolesAdmin } from "@/components/admin-workspace/governance";

export const metadata: Metadata = { title: "Roles & Permissions" };

export default function Page() {
  return (
    <Suspense>
      <RolesAdmin />
    </Suspense>
  );
}
