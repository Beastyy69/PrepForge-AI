import type { Metadata } from "next";
import { Suspense } from "react";
import { AuthPage } from "@/components/auth/auth-page";

export const metadata: Metadata = {
  title: "Sign up",
  description: "Create a free PrepForge AI account and get a personalised study plan for JEE, NEET, CAT, GATE, UPSC or placements.",
  alternates: { canonical: "/signup" },
};

export default function SignupPage() {
  return (
    <Suspense>
      <AuthPage mode="signup" />
    </Suspense>
  );
}
