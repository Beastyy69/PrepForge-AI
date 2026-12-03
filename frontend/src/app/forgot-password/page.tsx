import type { Metadata } from "next";
import { Suspense } from "react";
import { AuthPage } from "@/components/auth/auth-page";

export const metadata: Metadata = { title: "Forgot password", description: "Get a link to reset your PrepForge AI password.", robots: { index: false } };

export default function Page() {
  return (
    <Suspense>
      <AuthPage mode="forgot" />
    </Suspense>
  );
}
