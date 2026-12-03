"use client";

import { ArrowRight, Eye, EyeOff, GraduationCap, ShieldCheck, Star } from "lucide-react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { useEffect, useState } from "react";
import { BrandLogo } from "@/components/brand/brand-logo";
import { Alert, Button, Checkbox, Field, Input, Select, useToast } from "@/components/ui";
import { errorMessage } from "@/lib/api";
import { DEMO_ACCOUNTS, DEMO_PASSWORD, type Role, useSession } from "@/lib/session";
import { cn } from "@/lib/utils";

type Mode = "login" | "signup" | "admin";

function safeNext(next: string | null, role: Role) {
  if (next && next.startsWith("/") && !next.startsWith("//")) {
    if (role === "student" && next.startsWith("/admin")) return "/dashboard";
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
            ) : (
              <>
                New here?{" "}
                <Link href="/signup" className="font-medium text-primary hover:underline">
                  Create an account
                </Link>
              </>
            )}
          </p>
        </div>
        <div className="mx-auto flex w-full max-w-[400px] flex-1 flex-col justify-center py-10">
          {mode === "signup" ? <SignupForm /> : <LoginForm admin={mode === "admin"} />}
        </div>
        <p className="text-center text-xs text-muted">
          By continuing you agree to the PrepForge AI Terms and Privacy Policy.
        </p>
      </main>
    </div>
  );
}

function BrandPanel({ mode }: { mode: Mode }) {
  return (
    <aside className="relative isolate hidden flex-col justify-between overflow-hidden bg-navy-950 p-10 text-white lg:flex xl:p-14">
      <div className="bg-grid-dark mask-fade-b absolute inset-0 -z-10" />
      <div className="absolute -left-20 top-1/3 -z-10 h-[420px] w-[520px] rounded-full bg-[#3559f5]/25 blur-[120px]" />
      <Link href="/" aria-label="PrepForge AI home" className="w-fit rounded-md">
        <BrandLogo tone="dark" className="h-8" priority />
      </Link>
      <div className="max-w-md">
        {mode === "admin" ? (
          <>
            <ShieldCheck className="h-8 w-8 text-[#c9f65b]" aria-hidden />
            <h2 className="mt-6 text-3xl font-semibold leading-tight tracking-tight">Admin console</h2>
            <p className="mt-3 text-white/60">Manage users, content, mock tests, AI limits and billing. Every action is recorded in the audit log.</p>
          </>
        ) : (
          <>
            <div className="flex gap-0.5 text-[#c9f65b]" aria-hidden>
              {Array.from({ length: 5 }).map((_, i) => (
                <Star key={i} className="h-4 w-4 fill-current" />
              ))}
            </div>
            <blockquote className="mt-5 text-2xl font-medium leading-snug tracking-tight">
              “The weak-topic list showed calculus was costing me 30+ marks. Six weeks later I crossed 200 in mocks.”
            </blockquote>
            <p className="mt-5 text-sm text-white/55">Ritika Menon · JEE Main 2026, 98.7 percentile</p>
          </>
        )}
      </div>
      <dl className="grid grid-cols-3 gap-6 border-t border-white/10 pt-8">
        {[
          ["58k+", "students"],
          ["6.1M", "questions attempted"],
          ["+31", "avg. marks in 8 weeks"],
        ].map(([v, l]) => (
          <div key={l}>
            <dt className="sr-only">{l}</dt>
            <dd className="text-2xl font-semibold tnum">{v}</dd>
            <dd className="mt-0.5 text-xs text-white/50">{l}</dd>
          </div>
        ))}
      </dl>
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
  const { signIn, signInDemo, user, status } = useSession();
  const router = useRouter();
  const params = useSearchParams();
  const toast = useToast();
  const demoParam = params.get("demo");
  const preset: Role | null = admin ? "admin" : demoParam === "admin" || demoParam === "student" ? demoParam : null;
  const [email, setEmail] = useState(preset ? DEMO_ACCOUNTS[preset].email : "");
  const [password, setPassword] = useState(preset ? DEMO_PASSWORD : "");
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const [remember, setRemember] = useState(true);
  const next = params.get("next");

  // Already signed in: skip the form.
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
      const u = await signIn(email, password);
      if (admin && u.role !== "admin") throw new Error("This account doesn't have admin access.");
      router.push(safeNext(next, u.role));
    } catch (err) {
      setError(err instanceof Error && !("status" in err) ? err.message : errorMessage(err));
      setBusy(false);
    }
  }

  function demo(role: Role) {
    const u = signInDemo(role);
    toast({ title: `Signed in as ${u.name}`, description: role === "admin" ? "Demo super admin workspace" : "Demo student · JEE Main 2027" });
    router.push(safeNext(next, role));
  }

  return (
    <>
      <h1 className="text-2xl font-semibold tracking-tight">{admin ? "Sign in to the admin console" : "Welcome back"}</h1>
      <p className="mt-1.5 text-sm text-muted">{admin ? "Restricted to PrepForge staff accounts." : "Log in to continue your preparation."}</p>
      <form onSubmit={onSubmit} className="mt-8 space-y-4" noValidate>
        <Field label="Email" htmlFor="email">
          <Input id="email" type="email" autoComplete="email" value={email} onChange={(e) => setEmail(e.target.value)} required />
        </Field>
        <div className="space-y-1.5">
          <div className="flex items-center justify-between">
            <label htmlFor="password" className="text-sm font-medium">
              Password
            </label>
            <button
              type="button"
              className="text-xs font-medium text-primary hover:underline"
              onClick={() =>
                toast({
                  tone: "info",
                  title: "Password reset",
                  description: email ? `If ${email} has an account, a reset link is on its way.` : "Enter your email first, then click again.",
                })
              }
            >
              Forgot password?
            </button>
          </div>
          <PasswordInput id="password" autoComplete="current-password" value={password} onChange={(e) => setPassword(e.target.value)} required />
        </div>
        <Checkbox checked={remember} label="Keep me signed in on this device" onChange={setRemember} className="text-muted" />
        {error && <Alert tone="danger">{error}</Alert>}
        <Button type="submit" size="lg" className="w-full" loading={busy}>
          {admin ? "Sign in securely" : "Log in"}
        </Button>
      </form>

      <div className="mt-8 rounded-2xl border border-dashed border-border-strong bg-surface-muted/50 p-4">
        <p className="text-xs font-semibold uppercase tracking-wider text-muted">Explore with a demo account</p>
        <div className={cn("mt-3 grid gap-2", admin ? "grid-cols-1" : "grid-cols-2")}>
          {!admin && (
            <Button variant="secondary" onClick={() => demo("student")} className={cn(preset === "student" && "border-primary ring-2 ring-primary/20")}>
              <GraduationCap className="h-4 w-4" /> Student
            </Button>
          )}
          <Button variant="secondary" onClick={() => demo("admin")} className={cn(preset === "admin" && !admin && "border-primary ring-2 ring-primary/20")}>
            <ShieldCheck className="h-4 w-4" /> Admin
          </Button>
        </div>
        <p className="mt-3 text-xs leading-relaxed text-muted">
          Or log in with <span className="font-mono text-foreground">{admin ? DEMO_ACCOUNTS.admin.email : DEMO_ACCOUNTS.student.email}</span> /{" "}
          <span className="font-mono text-foreground">{DEMO_PASSWORD}</span>. Demo data is stored only in this browser.
        </p>
      </div>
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
  const { signUp } = useSession();
  const router = useRouter();
  const params = useSearchParams();
  const toast = useToast();
  const [name, setName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [exam, setExam] = useState("JEE Main 2027");
  const [agree, setAgree] = useState(true);
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const s = strength(password);
  const pro = params.get("plan") === "pro";

  async function onSubmit(e: React.FormEvent) {
    e.preventDefault();
    const next: Record<string, string> = {};
    if (name.trim().length < 2) next.name = "Enter your full name.";
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email)) next.email = "Enter a valid email address.";
    if (password.length < 8 || !/[A-Za-z]/.test(password) || !/\d/.test(password)) next.password = "Use at least 8 characters with letters and numbers.";
    if (!agree) next.agree = "Please accept the terms to continue.";
    setErrors(next);
    setError(null);
    if (Object.keys(next).length) return;
    setBusy(true);
    try {
      await signUp(name.trim(), email, password, exam);
      toast({ title: `Welcome to PrepForge, ${name.trim().split(" ")[0]}!`, description: pro ? "Your 7-day Pro trial has started." : "Your study plan is ready." });
      router.push("/dashboard?welcome=1");
    } catch (err) {
      setError(errorMessage(err));
      setBusy(false);
    }
  }

  return (
    <>
      <h1 className="text-2xl font-semibold tracking-tight">Create your account</h1>
      <p className="mt-1.5 text-sm text-muted">{pro ? "Start your 7-day Pro trial — no card needed today." : "Free forever. Your personalised plan is ready in 2 minutes."}</p>
      <form onSubmit={onSubmit} className="mt-8 space-y-4" noValidate>
        <Field label="Full name" htmlFor="name">
          <Input id="name" autoComplete="name" value={name} onChange={(e) => setName(e.target.value)} aria-invalid={!!errors.name} />
          {errors.name && <p className="text-xs text-danger">{errors.name}</p>}
        </Field>
        <Field label="Email" htmlFor="email">
          <Input id="email" type="email" autoComplete="email" value={email} onChange={(e) => setEmail(e.target.value)} aria-invalid={!!errors.email} />
          {errors.email && <p className="text-xs text-danger">{errors.email}</p>}
        </Field>
        <Field label="Password" htmlFor="password">
          <PasswordInput id="password" autoComplete="new-password" value={password} onChange={(e) => setPassword(e.target.value)} aria-invalid={!!errors.password} aria-describedby="pw-strength" />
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
        <Field label="Preparing for" htmlFor="exam">
          <Select id="exam" value={exam} onChange={(e) => setExam(e.target.value)}>
            {["JEE Main 2027", "NEET UG 2027", "CAT 2027", "GATE CS 2027", "UPSC CSE Prelims 2027", "Campus Placement 2027"].map((x) => (
              <option key={x}>{x}</option>
            ))}
          </Select>
        </Field>
        <div>
          <Checkbox checked={agree} onChange={setAgree} label="I agree to the Terms of Service and Privacy Policy" className="text-muted" />
          {errors.agree && <p className="mt-1 text-xs text-danger">{errors.agree}</p>}
        </div>
        {error && <Alert tone="danger">{error}</Alert>}
        <Button type="submit" size="lg" className="w-full" loading={busy}>
          Create account <ArrowRight className="h-4 w-4" />
        </Button>
      </form>
    </>
  );
}
