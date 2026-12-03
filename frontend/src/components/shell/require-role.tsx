"use client";

import { Lock } from "lucide-react";
import { usePathname, useRouter } from "next/navigation";
import { useEffect } from "react";
import { BrandLogo } from "@/components/brand/brand-logo";
import { LinkButton, Skeleton } from "@/components/ui";
import { type Role, useSession } from "@/lib/session";

/**
 * Client-side route protection (the site is a static export, so there is no server middleware).
 * - Signed out -> redirect to the right login page with ?next=
 * - Signed in with the wrong role -> "access restricted" screen
 */
export function RequireRole({ role, children }: { role: Role; children: React.ReactNode }) {
  const { status, user } = useSession();
  const router = useRouter();
  const pathname = usePathname();

  useEffect(() => {
    if (status === "anonymous") router.replace(`${role === "admin" ? "/admin/login" : "/login"}?next=${encodeURIComponent(pathname)}`);
  }, [status, role, router, pathname]);

  if (status !== "authenticated" || !user) return <ShellSkeleton />;

  // Admins may preview the student workspace; students never see the admin console.
  if (role === "admin" && user.role !== "admin")
    return (
      <main id="main" className="grid min-h-screen place-items-center bg-background px-4">
        <div className="max-w-md text-center">
          <BrandLogo className="mx-auto h-7" />
          <span className="mx-auto mt-10 grid h-12 w-12 place-items-center rounded-2xl bg-danger-soft text-danger">
            <Lock className="h-5 w-5" />
          </span>
          <h1 className="mt-5 text-2xl font-semibold tracking-tight">Admin access required</h1>
          <p className="mt-2 text-sm text-muted">
            You&apos;re signed in as <strong className="text-foreground">{user.email}</strong>, which is a student account. Ask a super admin to grant you a staff role.
          </p>
          <div className="mt-6 flex justify-center gap-2">
            <LinkButton href="/dashboard">Back to my dashboard</LinkButton>
            <LinkButton href="/admin/login" variant="secondary">
              Switch account
            </LinkButton>
          </div>
        </div>
      </main>
    );

  return <>{children}</>;
}

function ShellSkeleton() {
  return (
    <div className="flex min-h-screen bg-background" role="status" aria-label="Loading your workspace">
      <div className="hidden w-64 shrink-0 border-r border-border bg-surface p-4 lg:block">
        <Skeleton className="h-7 w-36" />
        <div className="mt-8 space-y-2.5">
          {Array.from({ length: 9 }).map((_, i) => (
            <Skeleton key={i} className="h-8 w-full" />
          ))}
        </div>
      </div>
      <div className="flex-1">
        <div className="h-16 border-b border-border bg-surface" />
        <div className="space-y-4 p-8">
          <Skeleton className="h-8 w-72" />
          <div className="grid gap-4 md:grid-cols-3">
            <Skeleton className="h-36" />
            <Skeleton className="h-36" />
            <Skeleton className="h-36" />
          </div>
          <Skeleton className="h-72" />
        </div>
      </div>
    </div>
  );
}
