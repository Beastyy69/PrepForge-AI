import { Suspense } from "react";
import { AppShell } from "@/components/layout/app-shell";
import { Spinner } from "@/components/ui";

// Signed-in pages are rendered in the browser after the session check (data is
// per-user and fetched client-side), so they are opted out of instant-navigation
// validation. AppShell reads the URL, so it sits inside a Suspense boundary.
export const instant = false;

export default function AppLayout({ children }: { children: React.ReactNode }) {
  return (
    <Suspense fallback={<Spinner label="Loading" />}>
      <AppShell>{children}</AppShell>
    </Suspense>
  );
}
