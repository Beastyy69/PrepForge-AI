import type { Metadata } from "next";
import { Suspense } from "react";
import { SettingsAdmin } from "@/components/admin-workspace/governance";

export const metadata: Metadata = { title: "Settings" };

export default function Page() {
  return (
    <Suspense>
      <SettingsAdmin />
    </Suspense>
  );
}
