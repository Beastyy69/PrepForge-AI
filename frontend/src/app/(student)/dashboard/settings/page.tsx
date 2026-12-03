import type { Metadata } from "next";
import { Suspense } from "react";
import { SettingsPage } from "@/components/student/settings";

export const metadata: Metadata = { title: "Profile & Settings" };

export default function Page() {
  return (
    <Suspense>
      <SettingsPage />
    </Suspense>
  );
}
