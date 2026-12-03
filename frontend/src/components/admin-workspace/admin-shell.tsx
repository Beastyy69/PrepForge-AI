"use client";

import {
  BarChart3,
  BookCopy,
  Bot,
  CreditCard,
  FileStack,
  GraduationCap,
  KeyRound,
  LayoutDashboard,
  LifeBuoy,
  ListTree,
  LogOut,
  Megaphone,
  ScrollText,
  Settings,
  ShieldCheck,
  Ticket,
  Timer,
  UserCog,
  Users,
  Wand2,
} from "lucide-react";
import { useRouter } from "next/navigation";
import { useMemo, useState } from "react";
import { NotificationBell, type NavGroup, type NavItem, type SearchEntry, ThemeToggle, WorkspaceShell } from "@/components/shell/workspace-shell";
import { Avatar, Menu, type MenuItem, useToast } from "@/components/ui";
import { ADMIN_USERS, TICKETS } from "@/lib/mock/admin";
import { QUESTIONS } from "@/lib/mock/questions";
import { ADMIN_ROLE_LABELS, type AdminRole, can, type Permission, useSession } from "@/lib/session";

type Item = NavItem & { permission?: Permission };

const GROUPS: { label?: string; items: Item[] }[] = [
  { items: [{ href: "/admin", label: "Overview", icon: LayoutDashboard, exact: true }] },
  {
    label: "People",
    items: [
      { href: "/admin/users", label: "Users", icon: Users, permission: "users.manage" },
      { href: "/admin/roles", label: "Roles & Permissions", icon: KeyRound, permission: "roles.manage" },
    ],
  },
  {
    label: "Learning content",
    items: [
      { href: "/admin/exams", label: "Exams & Courses", icon: GraduationCap, permission: "content.edit" },
      { href: "/admin/subjects", label: "Subjects & Topics", icon: ListTree, permission: "content.edit" },
      { href: "/admin/questions", label: "Question Bank", icon: BookCopy, permission: "content.edit" },
      { href: "/admin/mock-tests", label: "Mock Tests", icon: Timer, permission: "tests.manage" },
      { href: "/admin/content", label: "Content / Resources", icon: FileStack, permission: "content.edit" },
      { href: "/admin/ai", label: "AI Configuration", icon: Bot, permission: "ai.configure" },
      { href: "/admin-console", label: "Live AI generators", icon: Wand2, permission: "ai.configure" },
    ],
  },
  {
    label: "Business",
    items: [
      { href: "/admin/reports", label: "Analytics & Reports", icon: BarChart3, permission: "reports.view" },
      { href: "/admin/payments", label: "Subscriptions & Payments", icon: CreditCard, permission: "billing.view" },
      { href: "/admin/coupons", label: "Coupons", icon: Ticket, permission: "billing.view" },
    ],
  },
  {
    label: "Operations",
    items: [
      { href: "/admin/tickets", label: "Support Tickets", icon: LifeBuoy, permission: "support.handle" },
      { href: "/admin/announcements", label: "Announcements", icon: Megaphone, permission: "announcements.send" },
      { href: "/admin/audit-logs", label: "Audit Logs", icon: ScrollText, permission: "audit.view" },
      { href: "/admin/settings", label: "Settings", icon: Settings, permission: "settings.manage" },
    ],
  },
];

const ADMIN_NOTIFICATIONS = [
  { id: "an1", title: "Duplicate charge reported (TCK-3051)", body: "Urgent billing ticket assigned to Neha Kapoor.", time: "8 min ago", read: false, href: "/admin/tickets" },
  { id: "an2", title: "40 AI-generated questions awaiting review", body: "Definite Integration set · Content queue", time: "6 min ago", read: false, href: "/admin/content" },
  { id: "an3", title: "AI latency p95 above 4s", body: "Auto-scaled; latency back to 1.8s.", time: "3 h ago", read: false, href: "/admin/ai" },
  { id: "an4", title: "November revenue report is ready", body: "₹48.2L MRR · +6.1% MoM", time: "Yesterday", read: true, href: "/admin/reports" },
];

export function AdminShell({ children }: { children: React.ReactNode }) {
  const { user, signOut, setAdminRole } = useSession();
  const router = useRouter();
  const toast = useToast();
  const [notes, setNotes] = useState(ADMIN_NOTIFICATIONS);
  const openTickets = TICKETS.filter((t) => t.status === "Open").length;
  const review = QUESTIONS.filter((q) => q.status === "In review").length;

  const nav: NavGroup[] = useMemo(
    () =>
      GROUPS.map((g) => ({
        label: g.label,
        items: g.items
          .filter((i) => !i.permission || can(user, i.permission))
          .map((i) => ({
            ...i,
            badge: i.href === "/admin/tickets" ? openTickets : i.href === "/admin/questions" ? review : i.href === "/admin-console" ? "Live" : undefined,
          })),
      })).filter((g) => g.items.length),
    [user, openTickets, review],
  );

  const searchEntries = useMemo<SearchEntry[]>(
    () => [
      ...nav.flatMap((g) => g.items.map((i) => ({ label: i.label, href: i.href, group: "Pages" }))),
      ...(can(user, "users.manage") ? ADMIN_USERS.map((u) => ({ label: u.name, href: `/admin/users?q=${encodeURIComponent(u.email)}`, group: "User", hint: `${u.email} · ${u.plan}` })) : []),
      ...(can(user, "content.edit") ? QUESTIONS.map((q) => ({ label: q.text.slice(0, 64), href: `/admin/questions?q=${q.id}`, group: "Question", hint: `${q.id} · ${q.subject} · ${q.status}` })) : []),
      ...(can(user, "support.handle") ? TICKETS.map((t) => ({ label: t.subject, href: `/admin/tickets?id=${t.id}`, group: "Ticket", hint: `${t.id} · ${t.requester}` })) : []),
    ],
    [nav, user],
  );

  const roleItems: MenuItem[] = (Object.keys(ADMIN_ROLE_LABELS) as AdminRole[]).map((r) => ({
    label: `${user?.adminRole === r ? "✓ " : ""}${ADMIN_ROLE_LABELS[r]}`,
    icon: UserCog,
    disabled: user?.source !== "demo",
    onSelect: () => {
      setAdminRole(r);
      toast({ tone: "info", title: `Viewing as ${ADMIN_ROLE_LABELS[r]}`, description: "Navigation and actions now follow this role's permissions." });
    },
  }));

  return (
    <WorkspaceShell
      nav={nav}
      homeHref="/admin"
      areaLabel="Admin"
      tone="dark"
      searchEntries={searchEntries}
      searchPlaceholder="Search users, questions, tickets…"
      sidebarFooter={(collapsed) =>
        collapsed ? null : (
          <div className="rounded-xl bg-white/5 p-3 text-xs text-white/60">
            <p className="flex items-center gap-1.5 font-medium text-white">
              <ShieldCheck className="h-3.5 w-3.5 text-[#c9f65b]" /> {ADMIN_ROLE_LABELS[user?.adminRole ?? "super_admin"]}
            </p>
            <p className="mt-1">All actions are recorded in the audit log.</p>
          </div>
        )
      }
      topbarRight={
        <>
          <ThemeToggle />
          <NotificationBell
            items={notes}
            onMarkAll={() => setNotes((n) => n.map((x) => ({ ...x, read: true })))}
            onOpenItem={(id) => setNotes((n) => n.map((x) => (x.id === id ? { ...x, read: true } : x)))}
            viewAllHref="/admin/audit-logs"
          />
          <Menu
            label="Admin account menu"
            width="w-64"
            trigger={(props) => (
              <button {...props} type="button" className="ml-1 flex items-center gap-2 rounded-full p-0.5 hover:bg-surface-muted sm:rounded-lg sm:py-1 sm:pl-1 sm:pr-2">
                <Avatar name={user?.name ?? "Admin"} />
                <span className="hidden text-left leading-tight sm:block">
                  <span className="block max-w-36 truncate text-sm font-medium">{user?.name}</span>
                  <span className="block text-[11px] text-muted">{ADMIN_ROLE_LABELS[user?.adminRole ?? "super_admin"]}</span>
                </span>
              </button>
            )}
            items={[
              { heading: user?.email ?? "" },
              { label: "Settings", icon: Settings, onSelect: () => router.push("/admin/settings"), disabled: !can(user, "settings.manage") },
              { label: "Open student view", icon: GraduationCap, onSelect: () => router.push("/dashboard") },
              { separator: true },
              { heading: "View as role (demo)" },
              ...roleItems,
              { separator: true },
              {
                label: "Sign out",
                icon: LogOut,
                tone: "danger",
                onSelect: async () => {
                  await signOut();
                  router.push("/admin/login");
                },
              },
            ]}
          />
        </>
      }
    >
      {children}
    </WorkspaceShell>
  );
}
