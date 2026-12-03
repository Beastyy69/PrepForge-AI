import type { Metadata } from "next";
import { Suspense } from "react";
import { AuthPage } from "@/components/auth/auth-page";

export const metadata: Metadata = { title: "Reset password", description: "Choose a new PrepForge AI password.", robots: { index: false }, referrer: "no-referrer" };

export default function Page() {
  return (
    <Suspense>
      <AuthPage mode="reset" />
    </Suspense>
  );
}
