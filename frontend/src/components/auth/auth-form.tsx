"use client";

import { motion } from "motion/react";
import Link from "next/link";
import { BackendStatus } from "@/components/layout/backend-status";
import { CinematicBackground } from "@/components/motion/cinematic-background";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { Alert, Button, Card, Field, Input } from "@/components/ui";
import { errorMessage } from "@/lib/api";
import { useAuth } from "@/lib/auth";
import { Logo } from "@/components/layout/logo";

export function AuthForm({ mode }: { mode: "login" | "register" }) {
  const { login, register } = useAuth();
  const router = useRouter();
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function onSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const email = String(form.get("email")).trim().toLowerCase();
    setBusy(true);
    setError(null);
    try {
      if (mode === "login") await login(email, String(form.get("password")));
      else await register(String(form.get("name")), email, String(form.get("password")));
      router.push("/dashboard");
    } catch (e) {
      setError(errorMessage(e));
    } finally {
      setBusy(false);
    }
  }

  return (
    <AuthShell>
        <h1 className="mt-4 text-xl font-semibold">{mode === "login" ? "Log in" : "Create your account"}</h1>
        <form onSubmit={onSubmit} className="mt-6 space-y-4" noValidate={false}>
          {mode === "register" && (
            <Field label="Full name" htmlFor="name">
              <Input id="name" name="name" required maxLength={120} autoComplete="name" />
            </Field>
          )}
          <Field
            label="Email"
            htmlFor="email"
          >
            <Input id="email" name="email" type="email" required autoComplete="email" />
          </Field>
          <Field
            label="Password"
            htmlFor="password"
            hint={mode === "register" ? "At least 8 characters with letters and numbers." : undefined}
          >
            <Input
              id="password"
              name="password"
              type="password"
              required
              minLength={mode === "register" ? 8 : 1}
              maxLength={72}
              autoComplete={mode === "login" ? "current-password" : "new-password"}
            />
          </Field>
          {error && <Alert tone="danger">{error}</Alert>}
          <Button type="submit" className="w-full" loading={busy}>
            {mode === "login" ? "Log in" : "Create account"}
          </Button>
        </form>
        <p className="mt-4 text-center text-sm text-muted">
          {mode === "login" ? (
            <>No account? <Link className="text-primary underline" href="/register">Register</Link></>
          ) : (
            <>Already registered? <Link className="text-primary underline" href="/login">Log in</Link></>
          )}
        </p>
    </AuthShell>
  );
}

function AuthShell({ children }: { children: React.ReactNode }) {
  return (
    <main id="main" className="grid min-h-screen lg:grid-cols-2">
      <div className="flex items-center justify-center px-4 py-10">
      <motion.div
        className="w-full max-w-sm"
        initial={{ opacity: 0, y: 16 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.5, ease: [0.22, 1, 0.36, 1] }}
      >
      <Card className="w-full p-6 shadow-lg">
        <Link href="/" className="text-sm"><Logo markClassName="h-6 w-6" /></Link>
        {children}
        <BackendStatus className="mt-6 border-t border-border pt-4" />
      </Card>
      </motion.div>
      </div>
      {/* Right side: company logos background, NVIDIA first (sirf bade screen pe) */}
      <aside className="relative isolate hidden items-end justify-center overflow-hidden border-l border-border px-10 pb-24 lg:flex">
        <CinematicBackground />
        <p className="max-w-md text-center text-sm text-[#c9c3b8]/80">
          Practise like the real thing: timed tests, AI interviews and progress you can see.
        </p>
      </aside>
    </main>
  );
}
