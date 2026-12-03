"use client";

import {
  BarChart3,
  Bell,
  Bookmark,
  BookOpen,
  Brain,
  Briefcase,
  CalendarDays,
  Code2,
  Crosshair,
  Flame,
  LayoutDashboard,
  LogOut,
  MessagesSquare,
  Repeat,
  Settings,
  ShieldCheck,
  Sparkles,
  Timer,
  UserRound,
} from "lucide-react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useMemo } from "react";
import { NotificationBell, type NavGroup, type SearchEntry, ThemeToggle, WorkspaceShell } from "@/components/shell/workspace-shell";
import { Avatar, Menu, Tooltip } from "@/components/ui";
import { CHAPTERS } from "@/lib/mock/catalog";
import { QUESTIONS } from "@/lib/mock/questions";
import { STUDENT_PROFILE } from "@/lib/mock/student";
import { useStudentStore } from "@/lib/mock/student-store";
import { useSession } from "@/lib/session";

export function StudentShell({ children }: { children: React.ReactNode }) {
  const { user, signOut } = useSession();
  const store = useStudentStore();
  const router = useRouter();
  const unread = store.notifications.filter((n) => !n.read).length;
  const dueRevision = store.revision.filter((r) => r.due <= "2026-12-04").length;

  const nav: NavGroup[] = [
    {
      items: [
        { href: "/dashboard", label: "Overview", icon: LayoutDashboard, exact: true },
        { href: "/dashboard/study-plan", label: "Study Plan", icon: CalendarDays },
        { href: "/dashboard/practice", label: "AI Practice", icon: Brain },
        { href: "/dashboard/mock-tests", label: "Mock Tests", icon: Timer },
        { href: "/dashboard/question-bank", label: "Question Bank", icon: BookOpen },
      ],
    },
    {
      label: "Progress",
      items: [
        { href: "/dashboard/analytics", label: "Performance Analytics", icon: BarChart3 },
        { href: "/dashboard/weak-topics", label: "Weak Topics", icon: Crosshair },
        { href: "/dashboard/revision", label: "Revision Planner", icon: Repeat, badge: dueRevision || undefined },
        { href: "/dashboard/bookmarks", label: "Bookmarks", icon: Bookmark, badge: store.bookmarks.length ? String(store.bookmarks.length) : undefined },
        { href: "/dashboard/notifications", label: "Notifications", icon: Bell, badge: unread || undefined },
      ],
    },
    {
      label: "Placement prep · live",
      items: [
        { href: "/placement", label: "Placement hub", icon: Briefcase },
        { href: "/coding", label: "Coding practice", icon: Code2 },
        { href: "/interviews", label: "AI interviews", icon: MessagesSquare },
      ],
    },
    { items: [{ href: "/dashboard/settings", label: "Profile & Settings", icon: Settings }] },
  ];

  const searchEntries = useMemo<SearchEntry[]>(
    () => [
      ...nav.flatMap((g) => g.items.map((i) => ({ label: i.label, href: i.href, group: "Pages" }))),
      ...CHAPTERS.filter((c) => ["Physics", "Chemistry", "Mathematics"].includes(c.subject)).map((c) => ({
        label: c.name,
        href: `/dashboard/practice?topic=${encodeURIComponent(c.name)}`,
        group: "Practise",
        hint: `${c.subject} · ${c.topics.join(", ")}`,
      })),
      ...QUESTIONS.filter((q) => q.status === "Published").map((q) => ({
        label: q.text.length > 70 ? `${q.text.slice(0, 70)}…` : q.text,
        href: `/dashboard/question-bank?q=${encodeURIComponent(q.id)}`,
        group: "Question",
        hint: `${q.id} · ${q.subject} · ${q.chapter}`,
      })),
    ],
    // nav is rebuilt every render but only its labels/hrefs matter here
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [],
  );

  const goal = Math.round((STUDENT_PROFILE.todayMin / store.prefs.dailyGoalMin) * 100);

  return (
    <WorkspaceShell
      nav={nav}
      homeHref="/dashboard"
      searchEntries={searchEntries}
      searchPlaceholder="Search chapters, questions, pages…"
      sidebarFooter={(collapsed) =>
        collapsed ? (
          <Tooltip content={`${STUDENT_PROFILE.streak}-day streak`} side="right">
            <span className="mx-auto grid h-10 w-10 place-items-center rounded-lg bg-accent-soft text-[#4d6b0a] dark:text-accent">
              <Flame className="h-[18px] w-[18px]" />
            </span>
          </Tooltip>
        ) : (
          <div className="rounded-xl border border-border bg-gradient-to-br from-primary-soft to-surface p-3">
            <div className="flex items-center justify-between">
              <p className="flex items-center gap-1.5 text-xs font-semibold">
                <Flame className="h-3.5 w-3.5 text-[#e8970c]" /> {STUDENT_PROFILE.streak}-day streak
              </p>
              <span className="text-[11px] text-muted tnum">{Math.min(goal, 100)}% today</span>
            </div>
            <div className="mt-2 h-1.5 rounded-full bg-surface-muted">
              <div className="h-1.5 rounded-full bg-primary" style={{ width: `${Math.min(goal, 100)}%` }} />
            </div>
            <p className="mt-2 text-[11px] text-muted">{user?.targetExam ?? STUDENT_PROFILE.targetExam} · 49 days left</p>
          </div>
        )
      }
      topbarRight={
        <>
          <Link
            href="/dashboard/practice"
            className="hidden h-9 items-center gap-1.5 rounded-lg bg-primary px-3 text-sm font-medium text-white shadow-sm hover:bg-primary-hover md:inline-flex"
          >
            <Sparkles className="h-4 w-4" /> Ask AI tutor
          </Link>
          <ThemeToggle />
          <NotificationBell
            items={store.notifications}
            onMarkAll={store.markAllNotifications}
            onOpenItem={(id) => store.markNotification(id)}
            viewAllHref="/dashboard/notifications"
          />
          <Menu
            label="Account menu"
            trigger={(props) => (
              <button {...props} type="button" className="ml-1 flex items-center gap-2 rounded-full p-0.5 hover:bg-surface-muted sm:rounded-lg sm:py-1 sm:pl-1 sm:pr-2">
                <Avatar name={user?.name ?? "Student"} />
                <span className="hidden text-left leading-tight sm:block">
                  <span className="block max-w-32 truncate text-sm font-medium">{user?.name}</span>
                  <span className="block text-[11px] text-muted">{user?.plan} plan</span>
                </span>
              </button>
            )}
            items={[
              { heading: user?.email ?? "" },
              { label: "Profile", icon: UserRound, onSelect: () => router.push("/dashboard/settings") },
              { label: "Preferences", icon: Settings, onSelect: () => router.push("/dashboard/settings?tab=preferences") },
              ...(user?.role === "admin" ? [{ label: "Admin console", icon: ShieldCheck, onSelect: () => router.push("/admin") }] : []),
              { separator: true },
              {
                label: "Log out",
                icon: LogOut,
                tone: "danger",
                onSelect: async () => {
                  await signOut();
                  router.push("/login");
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
