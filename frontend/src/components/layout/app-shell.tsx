"use client";

import {
  BarChart3,
  BookOpen,
  Building2,
  Code2,
  FileText,
  LayoutDashboard,
  LogOut,
  MessagesSquare,
  Settings,
  ShieldCheck,
  Timer,
} from "lucide-react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useMemo } from "react";
import { BrandLogo } from "@/components/brand/brand-logo";
import { BackendStatus } from "@/components/layout/backend-status";
import { NotificationsBell } from "@/components/layout/notifications";
import { type NavGroup, type SearchEntry, ThemeToggle, WorkspaceShell } from "@/components/shell/workspace-shell";
import { Alert, Avatar, Button, Menu, Spinner } from "@/components/ui";
import { useAuth } from "@/lib/auth";
import { CATEGORY_LABELS } from "@/lib/utils";

const NAV: NavGroup[] = [
  { items: [{ href: "/dashboard", label: "Dashboard", icon: LayoutDashboard, exact: true }] },
  {
    label: "Practice",
    items: [
      { href: "/questions", label: "Question bank", icon: BookOpen },
      { href: "/companies", label: "Companies", icon: Building2 },
      { href: "/assessments", label: "Assessments", icon: Timer },
      { href: "/coding", label: "Coding", icon: Code2 },
    ],
  },
  {
    label: "Interview prep",
    items: [
      { href: "/interviews", label: "Mock interviews", icon: MessagesSquare },
      { href: "/resumes", label: "Resumes", icon: FileText },
    ],
  },
  { label: "Progress", items: [{ href: "/analytics", label: "Analytics", icon: BarChart3 }] },
  { items: [{ href: "/settings", label: "Settings", icon: Settings }] },
];

const ADMIN_GROUP: NavGroup = { label: "Admin", items: [{ href: "/admin", label: "Admin console", icon: ShieldCheck }] };

export function AppShell({ children }: { children: React.ReactNode }) {
  const { user, status, logout, refresh } = useAuth();
  const pathname = usePathname();
  const router = useRouter();

  useEffect(() => {
    if (status === "anonymous") router.replace(`${pathname.startsWith("/admin") ? "/admin/login" : "/login"}?next=${encodeURIComponent(pathname)}`);
  }, [status, router, pathname]);

  const isAdmin = user?.role === "admin";
  const nav = useMemo(() => (isAdmin ? [...NAV, ADMIN_GROUP] : NAV), [isAdmin]);

  const searchEntries = useMemo<SearchEntry[]>(
    () => [
      ...nav.flatMap((g) => g.items.map((i) => ({ label: i.label, href: i.href, group: "Pages" }))),
      ...Object.entries(CATEGORY_LABELS)
        .filter(([key]) => key !== "general")
        .map(([key, name]) => ({ label: name, href: `/questions?category=${key}`, group: "Practise", hint: "Question bank category" })),
    ],
    [nav],
  );

  if (status === "loading" || status === "anonymous")
    return (
      <div className="grid min-h-screen place-items-center bg-background">
        <Spinner label="Checking your session" />
      </div>
    );

  if (status === "offline")
    return (
      <main id="main" className="grid min-h-screen place-items-center bg-background px-4">
        <div className="w-full max-w-lg">
          <BrandLogo className="mx-auto mb-8 h-7" />
          <Alert tone="danger" title="Cannot reach the PrepForge server">
            <p>The backend API is not responding. It may be asleep, so it is being woken up automatically (can take up to a minute).</p>
            <BackendStatus className="mt-3" onOnline={refresh} />
            <Button className="mt-3" variant="secondary" size="sm" onClick={refresh}>
              Retry
            </Button>
          </Alert>
        </div>
      </main>
    );

  const signOut = async () => {
    await logout();
    router.push("/login");
  };

  return (
    <WorkspaceShell
      nav={nav}
      homeHref="/dashboard"
      searchEntries={searchEntries}
      searchPlaceholder="Search pages and categories…"
      sidebarFooter={(collapsed) => (collapsed ? null : <BackendStatus compact />)}
      topbarRight={
        <>
          <Link
            href="/interviews"
            className="hidden h-9 shrink-0 items-center gap-1.5 whitespace-nowrap rounded-lg bg-primary px-3 text-sm font-medium text-white shadow-sm hover:bg-primary-hover lg:inline-flex"
          >
            <MessagesSquare className="h-4 w-4" /> Mock interview
          </Link>
          <ThemeToggle />
          <NotificationsBell />
          <Menu
            label="Account menu"
            trigger={(props) => (
              <button {...props} type="button" className="ml-1 flex items-center gap-2 rounded-full p-0.5 hover:bg-surface-muted sm:rounded-lg sm:py-1 sm:pl-1 sm:pr-2">
                <Avatar name={user?.full_name ?? "You"} />
                <span className="hidden text-left leading-tight sm:block">
                  <span className="block max-w-32 truncate text-sm font-medium">{user?.full_name}</span>
                  <span className="block text-[11px] text-muted">{isAdmin ? "Administrator" : "Candidate"}</span>
                </span>
              </button>
            )}
            items={[
              { heading: user?.email ?? "" },
              { label: "Settings", icon: Settings, onSelect: () => router.push("/settings") },
              ...(isAdmin ? [{ label: "Admin console", icon: ShieldCheck, onSelect: () => router.push("/admin") }] : []),
              { separator: true },
              { label: "Log out", icon: LogOut, tone: "danger" as const, onSelect: signOut },
            ]}
          />
        </>
      }
    >
      {children}
    </WorkspaceShell>
  );
}
