import type { Metadata } from "next";
import { Suspense } from "react";
import { NotificationsPage } from "@/components/student/notifications";

export const metadata: Metadata = { title: "Notifications" };

export default function Page() {
  return (
    <Suspense>
      <NotificationsPage />
    </Suspense>
  );
}
