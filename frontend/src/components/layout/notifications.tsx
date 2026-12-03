"use client";

import { Bell } from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { api } from "@/lib/api";
import { useApi } from "@/lib/use-api";
import { cn } from "@/lib/utils";

type Notes = { unread: number; items: { id: number; message: string; created_at: string; read: boolean }[] };

/** Top-bar bell: e.g. "We corrected the answer to question #12 and updated your past scores." */
export function NotificationsBell() {
  const notes = useApi(() => api<Notes>("/notifications"));
  const [open, setOpen] = useState(false);
  const box = useRef<HTMLDivElement>(null);
  const unread = notes.data?.unread ?? 0;

  useEffect(() => {
    if (!open) return;
    const onDown = (e: MouseEvent) => !box.current?.contains(e.target as Node) && setOpen(false);
    const onKey = (e: KeyboardEvent) => e.key === "Escape" && setOpen(false);
    document.addEventListener("mousedown", onDown);
    document.addEventListener("keydown", onKey);
    return () => {
      document.removeEventListener("mousedown", onDown);
      document.removeEventListener("keydown", onKey);
    };
  }, [open]);

  async function toggle() {
    const next = !open;
    setOpen(next);
    if (next && unread > 0) {
      await api("/notifications/read-all", { method: "POST" }).catch(() => null);
    }
    if (!next) notes.reload();
  }

  return (
    <div ref={box} className="relative">
      <button
        type="button"
        onClick={toggle}
        aria-expanded={open}
        aria-label={unread > 0 ? `Notifications, ${unread} unread` : "Notifications"}
        className="relative grid h-9 w-9 place-items-center rounded-lg text-muted hover:bg-surface-muted hover:text-foreground"
      >
        <Bell className="h-[18px] w-[18px]" aria-hidden />
        {unread > 0 && <span className="absolute right-1.5 top-1.5 h-2 w-2 rounded-full bg-danger ring-2 ring-surface" />}
      </button>
      {open && (
        <div className="pop-in absolute right-0 top-full z-50 mt-2 w-80 overflow-hidden rounded-xl border border-border bg-surface-raised shadow-pop">
          <p className="border-b border-border px-4 py-3 text-sm font-semibold">Notifications</p>
          <ul className="scroll-thin max-h-80 overflow-y-auto p-1.5 text-sm">
            {(notes.data?.items ?? []).length === 0 && <li className="px-3 py-6 text-center text-muted">No notifications yet.</li>}
            {notes.data?.items.map((n) => (
              <li key={n.id} className={cn("rounded-lg px-3 py-2", !n.read && "bg-primary-soft/50")}>
                <span className={n.read ? "text-muted" : "font-medium"}>{n.message}</span>
                <span className="mt-0.5 block text-[11px] text-muted">{new Date(n.created_at).toLocaleString()}</span>
              </li>
            ))}
          </ul>
        </div>
      )}
    </div>
  );
}
