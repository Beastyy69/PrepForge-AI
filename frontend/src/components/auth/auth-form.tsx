"use client";

import { motion } from "motion/react";
import Link from "next/link";
import { BackendStatus } from "@/components/layout/backend-status";
import { CinematicBackground } from "@/components/motion/cinematic-background";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { Alert, Button, Card, Field, Input } from "@/components/ui";
import { ApiError, errorMessage } from "@/lib/api";
import { useAuth } from "@/lib/auth";

const RESEND_SECONDS = 60; // matches EMAIL_CODE_RESEND_SECONDS on the backend

export function AuthForm({ mode }: { mode: "login" | "register" }) {
  const { login, register } = useAuth();
  const router = useRouter();
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  // Set once a code has been emailed: the card switches to the "enter your code" step.
  const [pendingEmail, setPendingEmail] = useState<string | null>(null);

  async function onSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const form = new FormData(event.currentTarget);
    const email = String(form.get("email")).trim().toLowerCase();
    setBusy(true);
    setError(null);
    try {
      if (mode === "login") {
        await login(email, String(form.get("password")));
        router.push("/dashboard");
      } else {
        await register(String(form.get("name")), email, String(form.get("password")));
        setPendingEmail(email);
      }
    } catch (e) {
      if (e instanceof ApiError && e.code === "email_not_verified") setPendingEmail(email);
      else setError(errorMessage(e));
    } finally {
      setBusy(false);
    }
  }

  if (pendingEmail) {
    return (
      <AuthShell>
        <VerifyEmailStep
          email={pendingEmail}
          // From login the last code may be old/expired, so send a fresh one straight away.
          sendOnMount={mode === "login"}
          onBack={() => setPendingEmail(null)}
          onVerified={() => router.push("/dashboard")}
        />
      </AuthShell>
    );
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
            hint={mode === "register" ? "We'll send a 6-digit code to confirm it's yours." : undefined}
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

function VerifyEmailStep({
  email,
  sendOnMount,
  onBack,
  onVerified,
}: {
  email: string;
  sendOnMount: boolean;
  onBack: () => void;
  onVerified: () => void;
}) {
  const { verifyEmail, resendCode } = useAuth();
  const [code, setCode] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [cooldown, setCooldown] = useState(RESEND_SECONDS);

  useEffect(() => {
    if (cooldown <= 0) return;
    const t = setTimeout(() => setCooldown((s) => s - 1), 1000);
    return () => clearTimeout(t);
  }, [cooldown]);

  useEffect(() => {
    if (sendOnMount) resendCode(email).catch((e) => setError(errorMessage(e)));
  }, [sendOnMount, email, resendCode]);

  async function onSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setBusy(true);
    setError(null);
    setNotice(null);
    try {
      await verifyEmail(email, code);
      onVerified();
    } catch (e) {
      setError(errorMessage(e));
    } finally {
      setBusy(false);
    }
  }

  async function onResend() {
    setError(null);
    try {
      await resendCode(email);
      setCode("");
      setCooldown(RESEND_SECONDS);
      setNotice("A new code is on its way. Check your inbox and spam folder.");
    } catch (e) {
      setError(errorMessage(e));
    }
  }

  return (
    <>
      <h1 className="mt-4 text-xl font-semibold">Check your email</h1>
      <p className="mt-2 text-sm text-muted">
        We sent a 6-digit code to <span className="font-medium text-foreground">{email}</span>. It expires in 10 minutes.
      </p>
      <form onSubmit={onSubmit} className="mt-6 space-y-4">
        <Field label="Verification code" htmlFor="code">
          <Input
            id="code"
            name="code"
            required
            inputMode="numeric"
            autoComplete="one-time-code"
            pattern="\d{6}"
            maxLength={6}
            placeholder="123456"
            className="text-center font-mono text-lg tracking-[0.4em]"
            value={code}
            onChange={(e) => setCode(e.target.value.replace(/\D/g, "").slice(0, 6))}
            autoFocus
          />
        </Field>
        {error && <Alert tone="danger">{error}</Alert>}
        {notice && <Alert tone="success">{notice}</Alert>}
        <Button type="submit" className="w-full" loading={busy} disabled={code.length !== 6}>
          Verify email
        </Button>
      </form>
      <div className="mt-4 flex items-center justify-between text-sm">
        <button type="button" className="text-muted underline" onClick={onBack}>
          Use a different email
        </button>
        <button
          type="button"
          className="text-primary underline disabled:text-muted disabled:no-underline"
          onClick={onResend}
          disabled={cooldown > 0}
        >
          {cooldown > 0 ? `Resend code in ${cooldown}s` : "Resend code"}
        </button>
      </div>
    </>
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
        <Link href="/" className="text-sm font-semibold">PrepForge AI</Link>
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
