"use client";

import { Bell, BellOff, CalendarDays, Check, Flame, Info, Sparkles, Timer, Trash2 } from "lucide-react";
import Link from "next/link";
import { useState } from "react";
import { Button, Card, EmptyState, LinkButton, PageHeader, Tabs, Tooltip, useToast } from "@/components/ui";
import type { Notice } from "@/lib/mock/student";
import { useStudentStore } from "@/lib/mock/student-store";
import { cn } from "@/lib/utils";

const ICON: Record<Notice["kind"], React.ComponentType<{ className?: string }>> = { plan: CalendarDays, test: Timer, ai: Sparkles, streak: Flame, system: Info };
const TONE: Record<Notice["kind"], string> = {
  plan: "bg-primary-soft text-primary",
  test: "bg-[color-mix(in_oklab,var(--chart-3)_14%,transparent)] text-[var(--chart-3)]",
  ai: "bg-primary-soft text-primary",
  streak: "bg-warning-soft text-warning",
  system: "bg-surface-muted text-muted",
};

export function NotificationsPage() {
  const store = useStudentStore();
  const toast = useToast();
  const [tab, setTab] = useState<"all" | "unread" | "test" | "ai">("all");
  const list = store.notifications.filter((n) => (tab === "all" ? true : tab === "unread" ? !n.read : n.kind === tab));
  const unread = store.notifications.filter((n) => !n.read).length;

  return (
    <>
      <PageHeader
        eyebrow="Notifications"
        title="Updates & reminders"
        description="Mock schedules, plan changes from the AI, revision reminders and results."
        actions={
          <>
            <LinkButton href="/dashboard/settings?tab=notifications" variant="secondary">
              <Bell className="h-4 w-4" /> Notification settings
            </LinkButton>
            <Button onClick={() => { store.markAllNotifications(); toast({ title: "All caught up" }); }} disabled={!unread}>
              <Check className="h-4 w-4" /> Mark all read
            </Button>
          </>
        }
      />
      <Card className="p-0">
        <div className="px-5 pt-3">
          <Tabs
            label="Notification filters"
            value={tab}
            onChange={setTab}
            items={[
              { value: "all", label: "All", count: store.notifications.length },
              { value: "unread", label: "Unread", count: unread },
              { value: "test", label: "Tests" },
              { value: "ai", label: "AI updates" },
            ]}
          />
        </div>
        {list.length === 0 ? (
          <div className="p-6">
            <EmptyState icon={BellOff} title="No notifications here">
              You&apos;re all caught up.
            </EmptyState>
          </div>
        ) : (
          <ul className="divide-y divide-border">
            {list.map((n) => {
              const Icon = ICON[n.kind];
              return (
                <li key={n.id} className={cn("group flex gap-4 px-5 py-4 transition-colors", !n.read && "bg-primary-soft/30")}>
                  <span className={cn("grid h-10 w-10 shrink-0 place-items-center rounded-xl", TONE[n.kind])}>
                    <Icon className="h-[18px] w-[18px]" />
                  </span>
                  <div className="min-w-0 flex-1">
                    <div className="flex items-start gap-2">
                      <p className={cn("flex-1 text-sm", !n.read && "font-semibold")}>
                        {n.href ? (
                          <Link href={n.href} onClick={() => store.markNotification(n.id)} className="hover:underline">
                            {n.title}
                          </Link>
                        ) : (
                          n.title
                        )}
                      </p>
                      {!n.read && <span className="mt-1.5 h-2 w-2 shrink-0 rounded-full bg-primary" aria-label="Unread" />}
                    </div>
                    <p className="mt-0.5 text-sm text-muted">{n.body}</p>
                    <p className="mt-1.5 text-xs text-muted">{n.time}</p>
                  </div>
                  <div className="flex shrink-0 items-start gap-1 opacity-100 sm:opacity-0 sm:transition-opacity sm:group-focus-within:opacity-100 sm:group-hover:opacity-100">
                    <Tooltip content={n.read ? "Mark as unread" : "Mark as read"}>
                      <button type="button" onClick={() => store.markNotification(n.id, !n.read)} className="grid h-8 w-8 place-items-center rounded-lg text-muted hover:bg-surface-muted hover:text-foreground" aria-label={n.read ? "Mark as unread" : "Mark as read"}>
                        <Check className="h-4 w-4" />
                      </button>
                    </Tooltip>
                    <Tooltip content="Delete">
                      <button
                        type="button"
                        onClick={() => {
                          store.removeNotification(n.id);
                          toast({ title: "Notification deleted" });
                        }}
                        className="grid h-8 w-8 place-items-center rounded-lg text-muted hover:bg-danger-soft hover:text-danger"
                        aria-label="Delete notification"
                      >
                        <Trash2 className="h-4 w-4" />
                      </button>
                    </Tooltip>
                  </div>
                </li>
              );
            })}
          </ul>
        )}
      </Card>
    </>
  );
}
