import type { Metadata } from "next";
import { Suspense } from "react";
import { AuthPage } from "@/components/auth/auth-page";

// Kept for old links; /signup is the canonical sign-up page.
export const metadata: Metadata = { title: "Sign up", alternates: { canonical: "/signup" }, robots: { index: false } };

export default function RegisterPage() {
  return (
    <Suspense>
      <AuthPage mode="signup" />
    </Suspense>
  );
}
