import type { Metadata } from "next";
import { Suspense } from "react";
import { AnnouncementsAdmin } from "@/components/admin-workspace/support";

export const metadata: Metadata = { title: "Announcements" };

export default function Page() {
  return (
    <Suspense>
      <AnnouncementsAdmin />
    </Suspense>
  );
}
