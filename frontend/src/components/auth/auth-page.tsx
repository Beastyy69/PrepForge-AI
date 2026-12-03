"use client";

import { ArrowLeft, ArrowRight, Briefcase, Eye, EyeOff, KeyRound, MailCheck, ShieldCheck } from "lucide-react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { useEffect, useState } from "react";
import { BrandLogo } from "@/components/brand/brand-logo";
import { BackendStatus } from "@/components/layout/backend-status";
import { AnimatedBackground } from "@/components/motion/animated-background";
import { Alert, Button, Field, Input } from "@/components/ui";
import { api, errorMessage } from "@/lib/api";
import { useAuth, type User } from "@/lib/auth";
import { cn } from "@/lib/utils";

type Mode = "login" | "signup" | "admin" | "forgot" | "reset";

function safeNext(next: string | null, role: User["role"]) {
  if (next && next.startsWith("/") && !next.startsWith("//")) {
    if (role !== "admin" && next.startsWith("/admin")) return "/dashboard";
    return next;
  }
  return role === "admin" ? "/admin" : "/dashboard";
}

export function AuthPage({ mode }: { mode: Mode }) {
  return (
    <div className="grid min-h-screen bg-surface lg:grid-cols-[1.05fr_1fr]">
      <BrandPanel mode={mode} />
      <main id="main" className="flex flex-col px-4 py-8 sm:px-8">
        <div className="flex items-center justify-between">
          <Link href="/" className="rounded-md lg:invisible" aria-label="PrepForge AI home">
            <BrandLogo tone="auto" className="h-7" priority />
          </Link>
          <p className="text-sm text-muted">
            {mode === "signup" ? (
              <>
                Have an account?{" "}
                <Link href="/login" className="font-medium text-primary hover:underline">
                  Log in
                </Link>
              </>
            ) : mode === "forgot" || mode === "reset" ? (
              <>
                Remembered it?{" "}
                <Link href="/login" className="font-medium text-primary hover:underline">
                  Log in
                </Link>
              </>
            ) : mode === "admin" ? (
              <>
                Not an admin?{" "}
                <Link href="/login" className="font-medium text-primary hover:underline">
                  Candidate log in
                </Link>
              </>
            ) : (
              <>
                New here?{" "}
                <Link href="/register" className="font-medium text-primary hover:underline">
                  Create an account
                </Link>
              </>
            )}
          </p>
        </div>
        <div className="mx-auto flex w-full max-w-[400px] flex-1 flex-col justify-center py-10">
          {mode === "signup" ? (
            <SignupForm />
          ) : mode === "forgot" ? (
            <ForgotForm />
          ) : mode === "reset" ? (
            <ResetForm />
          ) : (
            <LoginForm admin={mode === "admin"} />
          )}
          <BackendStatus className="mt-8 border-t border-border pt-4" />
        </div>
        <p className="text-center text-xs text-muted">PrepForge AI is a free, open-source portfolio project. AI feedback is practice feedback, not a hiring prediction.</p>
      </main>
    </div>
  );
}

function BrandPanel({ mode }: { mode: Mode }) {
  return (
    <aside className="relative isolate hidden flex-col justify-between overflow-hidden bg-navy-950 p-10 text-white lg:flex xl:p-14">
      <AnimatedBackground intensity={0.9} />
      <Link href="/" aria-label="PrepForge AI home" className="w-fit rounded-md">
        <BrandLogo tone="dark" className="h-8" priority />
      </Link>
      <div className="max-w-md">
        {mode === "forgot" || mode === "reset" ? (
          <>
            <KeyRound className="h-8 w-8 text-[#c9f65b]" aria-hidden />
            <h2 className="mt-6 text-3xl font-semibold leading-tight tracking-tight">Locked out? It happens.</h2>
            <p className="mt-3 text-white/60">Reset links work once and expire after a short time. Setting a new password signs you out on every other device.</p>
          </>
        ) : mode === "admin" ? (
          <>
            <ShieldCheck className="h-8 w-8 text-[#c9f65b]" aria-hidden />
            <h2 className="mt-6 text-3xl font-semibold leading-tight tracking-tight">Admin console</h2>
            <p className="mt-3 text-white/60">
              Review questions, run the AI generators, manage the question and interview pools, companies and users. For accounts with the admin role only.
            </p>
          </>
        ) : (
          <>
            <Briefcase className="h-8 w-8 text-[#c9f65b]" aria-hidden />
            <h2 className="mt-6 text-3xl font-semibold leading-tight tracking-tight">Practise like the real thing.</h2>
            <p className="mt-3 text-white/60">Company-style aptitude tests, coding problems and AI mock interviews — with progress you can actually see.</p>
          </>
        )}
      </div>
      <ul className="grid grid-cols-3 gap-6 border-t border-white/10 pt-8 text-sm">
        {[
          ["Tests", "server-timed aptitude"],
          ["Code", "Python, C, C++, Java"],
          ["Interviews", "AI with follow-ups"],
        ].map(([v, l]) => (
          <li key={l}>
            <p className="text-xl font-semibold">{v}</p>
            <p className="mt-0.5 text-xs text-white/50">{l}</p>
          </li>
        ))}
      </ul>
    </aside>
  );
}

function PasswordInput(props: React.InputHTMLAttributes<HTMLInputElement>) {
  const [show, setShow] = useState(false);
  return (
    <div className="relative">
      <Input {...props} type={show ? "text" : "password"} className="pr-10" />
      <button
        type="button"
        onClick={() => setShow((s) => !s)}
        className="absolute right-1.5 top-1/2 grid h-7 w-7 -translate-y-1/2 place-items-center rounded-md text-muted hover:text-foreground"
        aria-label={show ? "Hide password" : "Show password"}
      >
        {show ? <EyeOff className="h-4 w-4" /> : <Eye className="h-4 w-4" />}
      </button>
    </div>
  );
}

function LoginForm({ admin }: { admin: boolean }) {
  const { login, logout, user, status } = useAuth();
  const router = useRouter();
  const params = useSearchParams();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const next = params.get("next");

  // Already signed in: skip the form (admins only for the admin page).
  useEffect(() => {
    if (status === "authenticated" && user && !(admin && user.role !== "admin")) router.replace(safeNext(next, user.role));
  }, [status, user, admin, next, router]);

  async function onSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    if (!email.trim() || !password) {
      setError("Enter your email and password.");
      return;
    }
    setBusy(true);
    try {
      const u = await login(email.trim().toLowerCase(), password);
      if (admin && u.role !== "admin") {
        await logout();
        setError("This account is not an administrator. Use the candidate log in page instead.");
        setBusy(false);
        return;
      }
      router.push(safeNext(next, u.role));
    } catch (err) {
      setError(errorMessage(err));
      setBusy(false);
    }
  }

  const signedInAsCandidate = admin && status === "authenticated" && user?.role !== "admin";

  return (
    <>
      <h1 className="text-2xl font-semibold tracking-tight">{admin ? "Administrator log in" : "Welcome back"}</h1>
      <p className="mt-1.5 text-sm text-muted">
        {admin ? "Admins are created with the CLI or promoted by another admin." : "Log in to continue your placement prep."}
      </p>
      {signedInAsCandidate && (
        <Alert tone="warning" className="mt-6" title={`Signed in as ${user?.email}`}>
          This account is not an administrator. Log in below with an admin account.
        </Alert>
      )}
      <form onSubmit={onSubmit} className="mt-8 space-y-4" noValidate>
        <Field label={admin ? "Admin email" : "Email"} htmlFor="email">
          <Input id="email" type="email" autoComplete={admin ? "username" : "email"} value={email} onChange={(e) => setEmail(e.target.value)} required />
        </Field>
        <div className="space-y-1.5">
          <div className="flex items-center justify-between">
            <label htmlFor="password" className="text-sm font-medium">
              Password
            </label>
            <Link href="/forgot-password" className="text-xs font-medium text-primary hover:underline">
              Forgot password?
            </Link>
          </div>
          <PasswordInput id="password" autoComplete="current-password" value={password} onChange={(e) => setPassword(e.target.value)} required />
        </div>
        {error && <Alert tone="danger">{error}</Alert>}
        <Button type="submit" size="lg" className="w-full" loading={busy}>
          {admin ? "Log in to admin" : "Log in"} <ArrowRight className="h-4 w-4" />
        </Button>
      </form>
    </>
  );
}

function strength(pw: string) {
  let s = 0;
  if (pw.length >= 8) s++;
  if (/[A-Z]/.test(pw) && /[a-z]/.test(pw)) s++;
  if (/\d/.test(pw)) s++;
  if (/[^A-Za-z0-9]/.test(pw) || pw.length >= 12) s++;
  return s;
}

function SignupForm() {
  const { register } = useAuth();
  const router = useRouter();
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const s = strength(password);

  async function onSubmit(e: React.FormEvent) {
    e.preventDefault();
    const next: Record<string, string> = {};
    if (name.trim().length < 2) next.name = "Enter your full name.";
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) next.email = "Enter a valid email address.";
    if (password.length < 8 || !/[A-Za-z]/.test(password) || !/\d/.test(password)) next.password = "Use at least 8 characters with letters and numbers.";
    setErrors(next);
    setError(null);
    if (Object.keys(next).length) return;
    setBusy(true);
    try {
      await register(name.trim(), email.trim().toLowerCase(), password);
      router.push("/dashboard");
    } catch (err) {
      setError(errorMessage(err));
      setBusy(false);
    }
  }

  return (
    <>
      <h1 className="text-2xl font-semibold tracking-tight">Create your account</h1>
      <p className="mt-1.5 text-sm text-muted">Free to use. Start practising straight away.</p>
      <form onSubmit={onSubmit} className="mt-8 space-y-4" noValidate>
        <Field label="Full name" htmlFor="name">
          <Input id="name" autoComplete="name" maxLength={120} value={name} onChange={(e) => setName(e.target.value)} aria-invalid={!!errors.name} />
          {errors.name && <p className="text-xs text-danger">{errors.name}</p>}
        </Field>
        <Field label="Email" htmlFor="email">
          <Input id="email" type="email" autoComplete="email" value={email} onChange={(e) => setEmail(e.target.value)} aria-invalid={!!errors.email} />
          {errors.email && <p className="text-xs text-danger">{errors.email}</p>}
        </Field>
        <Field label="Password" htmlFor="password">
          <PasswordInput
            id="password"
            autoComplete="new-password"
            maxLength={72}
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            aria-invalid={!!errors.password}
            aria-describedby="pw-strength"
          />
          <div id="pw-strength" className="flex items-center gap-2 pt-1" aria-live="polite">
            <div className="flex flex-1 gap-1">
              {[0, 1, 2, 3].map((i) => (
                <span key={i} className={cn("h-1 flex-1 rounded-full", i < s ? (s <= 1 ? "bg-danger" : s === 2 ? "bg-warning" : "bg-success") : "bg-surface-muted")} />
              ))}
            </div>
            <span className="w-14 text-right text-xs text-muted">{password ? ["Weak", "Weak", "Fair", "Good", "Strong"][s] : ""}</span>
          </div>
          {errors.password && <p className="text-xs text-danger">{errors.password}</p>}
        </Field>
        {error && <Alert tone="danger">{error}</Alert>}
        <Button type="submit" size="lg" className="w-full" loading={busy}>
          Create account <ArrowRight className="h-4 w-4" />
        </Button>
      </form>
    </>
  );
}

const PASSWORD_RULE = "Use at least 8 characters with letters and numbers.";

function ForgotForm() {
  const [email, setEmail] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [result, setResult] = useState<{ message: string; delivery: "email" | "unavailable" } | null>(null);

  async function onSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email.trim())) {
      setError("Enter the email you signed up with.");
      return;
    }
    setBusy(true);
    try {
      setResult(await api<{ message: string; delivery: "email" | "unavailable" }>("/auth/forgot-password", { method: "POST", body: { email: email.trim().toLowerCase() } }));
    } catch (err) {
      setError(errorMessage(err));
    } finally {
      setBusy(false);
    }
  }

  if (result)
    return (
      <>
        <span className={cn("grid h-12 w-12 place-items-center rounded-2xl", result.delivery === "email" ? "bg-success-soft text-success" : "bg-warning-soft text-warning")}>
          {result.delivery === "email" ? <MailCheck className="h-6 w-6" /> : <KeyRound className="h-6 w-6" />}
        </span>
        <h1 className="mt-6 text-2xl font-semibold tracking-tight">{result.delivery === "email" ? "Check your email" : "Ask an admin for a link"}</h1>
        <p className="mt-2 text-sm leading-relaxed text-muted">{result.message}</p>
        <div className="mt-8 flex flex-col gap-2 sm:flex-row">
          <Button variant="secondary" onClick={() => setResult(null)}>
            Try another email
          </Button>
          <Link href="/login" className="inline-flex h-10 items-center justify-center gap-1.5 rounded-lg px-4 text-sm font-medium text-primary hover:underline">
            <ArrowLeft className="h-4 w-4" /> Back to log in
          </Link>
        </div>
      </>
    );

  return (
    <>
      <h1 className="text-2xl font-semibold tracking-tight">Forgot your password?</h1>
      <p className="mt-1.5 text-sm text-muted">Enter your account email and we&apos;ll send you a link to choose a new one.</p>
      <form onSubmit={onSubmit} className="mt-8 space-y-4" noValidate>
        <Field label="Email" htmlFor="email">
          <Input id="email" type="email" autoComplete="email" value={email} onChange={(e) => setEmail(e.target.value)} required autoFocus />
        </Field>
        {error && <Alert tone="danger">{error}</Alert>}
        <Button type="submit" size="lg" className="w-full" loading={busy}>
          Send reset link <ArrowRight className="h-4 w-4" />
        </Button>
      </form>
    </>
  );
}

function ResetForm() {
  const params = useSearchParams();
  const router = useRouter();
  const { refresh } = useAuth();
  const token = params.get("token") ?? "";
  const [check, setCheck] = useState<{ state: "checking" | "valid" | "invalid"; email?: string; message?: string }>({ state: "checking" });
  const [password, setPassword] = useState("");
  const [confirm, setConfirm] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const s = strength(password);

  useEffect(() => {
    let cancelled = false;
    if (!token) {
      // eslint-disable-next-line react-hooks/set-state-in-effect -- no token in the URL: nothing to check
      setCheck({ state: "invalid", message: "This page needs the link from your reset email." });
      return;
    }
    api<{ email: string }>("/auth/reset-password/check", { method: "POST", body: { token } })
      .then((r) => !cancelled && setCheck({ state: "valid", email: r.email }))
      .catch((e) => !cancelled && setCheck({ state: "invalid", message: errorMessage(e) }));
    return () => {
      cancelled = true;
    };
  }, [token]);

  async function onSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    if (password.length < 8 || !/[A-Za-z]/.test(password) || !/\d/.test(password)) return setError(PASSWORD_RULE);
    if (password !== confirm) return setError("The two passwords don't match.");
    setBusy(true);
    try {
      await api("/auth/reset-password", { method: "POST", body: { token, new_password: password } });
      await refresh();
      router.replace("/dashboard");
    } catch (err) {
      setError(errorMessage(err));
      setBusy(false);
    }
  }

  if (check.state === "checking") return <p className="text-sm text-muted">Checking your reset link…</p>;

  if (check.state === "invalid")
    return (
      <>
        <h1 className="text-2xl font-semibold tracking-tight">Link not valid</h1>
        <p className="mt-2 text-sm leading-relaxed text-muted">{check.message}</p>
        <div className="mt-8">
          <Link href="/forgot-password" className="inline-flex h-11 items-center gap-1.5 rounded-lg bg-primary px-5 text-sm font-medium text-white hover:bg-primary-hover">
            Request a new link <ArrowRight className="h-4 w-4" />
          </Link>
        </div>
      </>
    );

  return (
    <>
      <h1 className="text-2xl font-semibold tracking-tight">Choose a new password</h1>
      <p className="mt-1.5 text-sm text-muted">
        For <span className="font-medium text-foreground">{check.email}</span>. You&apos;ll be signed in straight after.
      </p>
      <form onSubmit={onSubmit} className="mt-8 space-y-4" noValidate>
        <Field label="New password" htmlFor="new-password">
          <PasswordInput id="new-password" autoComplete="new-password" maxLength={72} value={password} onChange={(e) => setPassword(e.target.value)} aria-describedby="pw-strength" autoFocus />
          <div id="pw-strength" className="flex items-center gap-2 pt-1" aria-live="polite">
            <div className="flex flex-1 gap-1">
              {[0, 1, 2, 3].map((i) => (
                <span key={i} className={cn("h-1 flex-1 rounded-full", i < s ? (s <= 1 ? "bg-danger" : s === 2 ? "bg-warning" : "bg-success") : "bg-surface-muted")} />
              ))}
            </div>
            <span className="w-14 text-right text-xs text-muted">{password ? ["Weak", "Weak", "Fair", "Good", "Strong"][s] : ""}</span>
          </div>
        </Field>
        <Field label="Confirm new password" htmlFor="confirm-password">
          <PasswordInput id="confirm-password" autoComplete="new-password" maxLength={72} value={confirm} onChange={(e) => setConfirm(e.target.value)} />
        </Field>
        {error && <Alert tone="danger">{error}</Alert>}
        <Button type="submit" size="lg" className="w-full" loading={busy}>
          Set new password <ArrowRight className="h-4 w-4" />
        </Button>
      </form>
    </>
  );
}
