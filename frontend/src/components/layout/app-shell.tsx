"use client";

import {
  BarChart3,
  BookOpen,
  Briefcase,
  Building2,
  Code2,
  FileText,
  LayoutDashboard,
  LogOut,
  Menu,
  MessagesSquare,
  Settings,
  Shield,
  Timer,
  X,
} from "lucide-react";
import { motion } from "motion/react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { BackendStatus } from "@/components/layout/backend-status";
import { Logo } from "@/components/layout/logo";
import { NotificationsBell } from "@/components/layout/notifications";
import { Alert, Button, Spinner } from "@/components/ui";
import { useAuth } from "@/lib/auth";
import { cn } from "@/lib/utils";

const NAV = [
  { href: "/dashboard", label: "← Main workspace", icon: LayoutDashboard },
  { href: "/placement", label: "Placement hub", icon: Briefcase },
  { href: "/questions", label: "Question bank", icon: BookOpen },
  { href: "/companies", label: "Companies", icon: Building2 },
  { href: "/assessments", label: "Assessments", icon: Timer },
  { href: "/coding", label: "Coding", icon: Code2 },
  { href: "/interviews", label: "Interviews", icon: MessagesSquare },
  { href: "/resumes", label: "Resumes", icon: FileText },
  { href: "/analytics", label: "Analytics", icon: BarChart3 },
  { href: "/settings", label: "Settings", icon: Settings },
];

export function AppShell({ children }: { children: React.ReactNode }) {
  const { user, status, logout, refresh } = useAuth();
  const pathname = usePathname();
  const router = useRouter();
  const [open, setOpen] = useState(false);

  useEffect(() => {
    if (status === "anonymous") router.replace(`${pathname.startsWith("/admin") ? "/admin/login" : "/login"}?next=${encodeURIComponent(pathname)}`);
  }, [status, router, pathname]);

  if (status === "loading" || status === "anonymous") return <Spinner label="Checking your session" />;
  if (status === "offline")
    return (
      <main id="main" className="mx-auto max-w-lg p-8">
        <Alert tone="danger" title="Cannot reach the PrepForge server">
          <p>The backend API is not responding. It may be asleep, so it is being woken up automatically (can take up to a minute).</p>
          <BackendStatus className="mt-3" onOnline={refresh} />
          <Button className="mt-3" variant="secondary" size="sm" onClick={refresh}>Retry</Button>
        </Alert>
      </main>
    );

  const nav = user?.role === "admin" ? [...NAV, { href: "/admin-console", label: "Live admin console", icon: Shield }] : NAV;

  const links = (
    <ul className="space-y-1">
      {nav.map(({ href, label, icon: Icon }) => {
        const active = href !== "/dashboard" && (pathname === href || pathname.startsWith(`${href}/`));
        return (
          <li key={href}>
            <Link
              href={href}
              onClick={() => setOpen(false)}
              aria-current={active ? "page" : undefined}
              className={cn(
                "flex items-center gap-3 rounded-md px-3 py-2 text-sm",
                active ? "bg-primary-soft font-medium text-primary" : "text-muted hover:bg-surface-muted hover:text-foreground",
              )}
            >
              <Icon className="h-4 w-4" aria-hidden />
              {label}
            </Link>
          </li>
        );
      })}
    </ul>
  );

  return (
    <div className="min-h-screen lg:flex">
      <header className="flex items-center justify-between border-b border-border bg-surface px-4 py-3 lg:hidden">
        <Link href="/placement" aria-label="PrepForge AI placement hub"><Logo /></Link>
        <div className="flex items-center gap-1">
          <Button
            variant="ghost"
            size="sm"
            className="text-danger"
            onClick={async () => {
              await logout();
              router.push("/login");
            }}
          >
            <LogOut className="h-4 w-4" aria-hidden /> Log out
          </Button>
          <Button variant="ghost" size="sm" aria-expanded={open} aria-controls="mobile-nav" onClick={() => setOpen(!open)}>
            {open ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
            <span className="sr-only">Menu</span>
          </Button>
        </div>
      </header>
      {open && (
        <nav id="mobile-nav" aria-label="Main" className="border-b border-border bg-surface p-3 lg:hidden">
          {links}
        </nav>
      )}
      {/* Sidebar stays in view (sticky, full screen height); account + Log out sit at the TOP so they are always
          visible, and only the page links scroll if the screen is short. */}
      <aside className="sticky top-0 hidden h-screen w-60 shrink-0 flex-col border-r border-border bg-surface p-4 lg:flex">
        <Link href="/placement" className="mb-4 px-2"><Logo /></Link>
        <div className="mb-4 rounded-lg border border-border bg-surface-muted/50 p-2">
          <div className="flex items-center gap-2">
            <div className="min-w-0 flex-1">
              <p className="truncate px-1 text-sm font-medium">{user?.full_name}</p>
              <p className="truncate px-1 text-xs text-muted">{user?.email}</p>
            </div>
            <Button
              variant="ghost"
              size="sm"
              title="Log out"
              className="shrink-0 text-danger"
              onClick={async () => {
                await logout();
                router.push("/login");
              }}
            >
              <LogOut className="h-4 w-4" aria-hidden /> Log out
            </Button>
          </div>
          <div className="mt-1 flex items-center justify-between gap-1">
            <NotificationsBell />
          </div>
          <BackendStatus compact className="mt-1" />
        </div>
        <nav aria-label="Main" className="no-scrollbar min-h-0 flex-1 overflow-y-auto">{links}</nav>
      </aside>
      <main id="main" className="min-w-0 flex-1 px-4 py-6 sm:px-8">
        {/* Page badalne pe halka fade + upar aana (professional, 250ms) */}
        <motion.div
          key={pathname}
          className="mx-auto max-w-6xl"
          initial={{ opacity: 0, y: 8 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.25, ease: "easeOut" }}
        >
          {children}
        </motion.div>
      </main>
    </div>
  );
}
