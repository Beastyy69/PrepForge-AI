"use client";

import { Bell } from "lucide-react";
import { useState } from "react";
import { Button } from "@/components/ui";
import { api } from "@/lib/api";
import { useApi } from "@/lib/use-api";

type Notes = { unread: number; items: { id: number; message: string; created_at: string; read: boolean }[] };

/** Small bell: e.g. "We corrected the answer to question #12 and updated your past scores." */
export function NotificationsBell() {
  const notes = useApi(() => api<Notes>("/notifications"));
  const [open, setOpen] = useState(false);
  const unread = notes.data?.unread ?? 0;

  async function toggle() {
    setOpen(!open);
    if (!open && unread > 0) {
      await api("/notifications/read-all", { method: "POST" }).catch(() => null);
    }
    if (open) notes.reload();
  }

  return (
    <div className="relative">
      <Button variant="ghost" size="sm" className="w-full justify-start" aria-expanded={open} onClick={toggle}>
        <Bell className="h-4 w-4" aria-hidden /> Notifications
        {unread > 0 && (
          <span className="ml-auto rounded-full bg-danger px-1.5 text-xs text-white" aria-label={`${unread} unread`}>{unread}</span>
        )}
      </Button>
      {open && (
        <ul className="mt-1 max-h-64 space-y-2 overflow-y-auto rounded-md border border-border bg-surface p-2 text-xs">
          {(notes.data?.items ?? []).length === 0 && <li className="text-muted">No notifications yet.</li>}
          {notes.data?.items.map((n) => (
            <li key={n.id} className={n.read ? "text-muted" : "font-medium"}>
              {n.message}
              <span className="block text-[10px] text-muted">{new Date(n.created_at).toLocaleString()}</span>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
