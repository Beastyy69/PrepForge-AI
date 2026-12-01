"use client";

import { ShieldCheck } from "lucide-react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { Alert, Button, Card, Field, Input } from "@/components/ui";
import { errorMessage } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { Logo } from "@/components/layout/logo";

/** Admin sign-in: same session as the app, but only administrator accounts get through. */
export function AdminLogin() {
  const { user, status, login, logout } = useAuth();
  const router = useRouter();
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  // Already signed in as an admin: go straight to the dashboard.
  useEffect(() => {
    if (status === "authenticated" && user?.role === "admin") router.replace("/admin");
  }, [status, user?.role, router]);

  async function onSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    setBusy(true);
    setError(null);
    try {
      const signedIn = await login(String(form.get("email")), String(form.get("password")));
      if (signedIn.role !== "admin") {
        await logout();
        setError("This account is not an administrator. Use the normal log in page instead.");
        return;
      }
      router.replace("/admin");
    } catch (e) {
      setError(errorMessage(e));
    } finally {
      setBusy(false);
    }
  }

  const signedInAsCandidate = status === "authenticated" && user?.role !== "admin";

  return (
    <main id="main" className="flex min-h-screen items-center justify-center bg-surface-muted px-4 py-10">
      <Card className="w-full max-w-sm p-6 shadow-lg">
        <div className="flex items-center gap-2 text-sm">
          <Logo markClassName="h-6 w-6" suffix="Admin" />
          <ShieldCheck className="ml-auto h-5 w-5 text-primary" aria-hidden />
        </div>
        <h1 className="mt-4 text-xl font-semibold">Administrator log in</h1>
        <p className="mt-1 text-sm text-muted">For accounts with the admin role. Admins are created with the CLI or promoted by another admin.</p>
        {signedInAsCandidate && (
          <Alert tone="warning" className="mt-4" title={`Signed in as ${user?.email}`}>
            This account is not an administrator. Log in below with an admin account.
          </Alert>
        )}
        <form onSubmit={onSubmit} className="mt-6 space-y-4">
          <Field label="Admin email" htmlFor="admin-email">
            <Input id="admin-email" name="email" type="email" required autoComplete="username" />
          </Field>
          <Field label="Password" htmlFor="admin-password">
            <Input id="admin-password" name="password" type="password" required autoComplete="current-password" />
          </Field>
          {error && <Alert tone="danger">{error}</Alert>}
          <Button type="submit" className="w-full" loading={busy}>Log in to admin</Button>
        </form>
        <p className="mt-4 text-center text-sm text-muted">
          Not an admin? <Link href="/login" className="text-primary underline">Candidate log in</Link>
        </p>
      </Card>
    </main>
  );
}
