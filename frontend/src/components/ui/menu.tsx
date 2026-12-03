"use client";

import { useEffect, useId, useRef, useState } from "react";
import { cn } from "@/lib/utils";

export type MenuItem =
  | {
      label: React.ReactNode;
      onSelect: () => void;
      icon?: React.ComponentType<{ className?: string }>;
      tone?: "danger";
      disabled?: boolean;
      hint?: string;
    }
  | { separator: true }
  | { heading: string };

/** Accessible dropdown: Enter/Space/ArrowDown opens, arrows move, Escape closes and returns focus. */
export function Menu({
  trigger,
  items,
  align = "end",
  label,
  className,
  width = "w-56",
}: {
  trigger: (props: React.ButtonHTMLAttributes<HTMLButtonElement> & { ref: React.Ref<HTMLButtonElement> }) => React.ReactNode;
  items: MenuItem[];
  align?: "start" | "end";
  label: string;
  className?: string;
  width?: string;
}) {
  const [open, setOpen] = useState(false);
  const btn = useRef<HTMLButtonElement>(null);
  const list = useRef<HTMLDivElement>(null);
  const id = useId();

  useEffect(() => {
    if (!open) return;
    const first = list.current?.querySelector<HTMLElement>('[role="menuitem"]:not([disabled])');
    first?.focus();
    function onDown(e: MouseEvent) {
      if (!list.current?.contains(e.target as Node) && !btn.current?.contains(e.target as Node)) setOpen(false);
    }
    document.addEventListener("mousedown", onDown);
    return () => document.removeEventListener("mousedown", onDown);
  }, [open]);

  function onKey(e: React.KeyboardEvent) {
    const els = Array.from(list.current?.querySelectorAll<HTMLElement>('[role="menuitem"]:not([disabled])') ?? []);
    const i = els.indexOf(document.activeElement as HTMLElement);
    if (e.key === "ArrowDown") {
      e.preventDefault();
      els[(i + 1) % els.length]?.focus();
    } else if (e.key === "ArrowUp") {
      e.preventDefault();
      els[(i - 1 + els.length) % els.length]?.focus();
    } else if (e.key === "Escape" || e.key === "Tab") {
      setOpen(false);
      btn.current?.focus();
    }
  }

  return (
    <div className={cn("relative inline-flex", className)}>
      {trigger({
        ref: btn,
        "aria-haspopup": "menu",
        "aria-expanded": open,
        "aria-controls": open ? id : undefined,
        "aria-label": label,
        onClick: () => setOpen((o) => !o),
        onKeyDown: (e) => {
          if (e.key === "ArrowDown") {
            e.preventDefault();
            setOpen(true);
          }
        },
      })}
      {open && (
        <div
          ref={list}
          id={id}
          role="menu"
          aria-label={label}
          onKeyDown={onKey}
          className={cn(
            "pop-in absolute top-full z-[70] mt-2 rounded-xl border border-border bg-surface-raised p-1.5 shadow-pop",
            width,
            align === "end" ? "right-0" : "left-0",
          )}
        >
          {items.map((item, i) => {
            if ("separator" in item) return <div key={i} role="separator" className="my-1 h-px bg-border" />;
            if ("heading" in item)
              return (
                <p key={i} className="px-2.5 pb-1 pt-1.5 text-[11px] font-semibold uppercase tracking-wider text-muted">
                  {item.heading}
                </p>
              );
            const Icon = item.icon;
            return (
              <button
                key={i}
                type="button"
                role="menuitem"
                disabled={item.disabled}
                onClick={() => {
                  setOpen(false);
                  item.onSelect();
                }}
                className={cn(
                  "flex w-full items-center gap-2.5 rounded-lg px-2.5 py-2 text-left text-sm outline-none hover:bg-surface-muted focus:bg-surface-muted disabled:opacity-50",
                  item.tone === "danger" && "text-danger",
                )}
              >
                {Icon && <Icon className="h-4 w-4 shrink-0 text-muted" />}
                <span className="min-w-0 flex-1 truncate">{item.label}</span>
                {item.hint && <span className="text-xs text-muted">{item.hint}</span>}
              </button>
            );
          })}
        </div>
      )}
    </div>
  );
}
