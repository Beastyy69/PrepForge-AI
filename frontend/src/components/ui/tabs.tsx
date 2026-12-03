"use client";

import { useId, useRef } from "react";
import { cn } from "@/lib/utils";

export type TabItem<T extends string> = { value: T; label: React.ReactNode; count?: number };

/** Accessible tab list (arrow keys move between tabs). Render the panel yourself based on `value`. */
export function Tabs<T extends string>({
  items,
  value,
  onChange,
  className,
  variant = "underline",
  label,
}: {
  items: TabItem<T>[];
  value: T;
  onChange: (v: T) => void;
  className?: string;
  variant?: "underline" | "pill";
  label: string;
}) {
  const id = useId();
  const refs = useRef<(HTMLButtonElement | null)[]>([]);

  function onKey(e: React.KeyboardEvent, index: number) {
    let next = index;
    if (e.key === "ArrowRight") next = (index + 1) % items.length;
    else if (e.key === "ArrowLeft") next = (index - 1 + items.length) % items.length;
    else if (e.key === "Home") next = 0;
    else if (e.key === "End") next = items.length - 1;
    else return;
    e.preventDefault();
    refs.current[next]?.focus();
    onChange(items[next].value);
  }

  return (
    <div
      role="tablist"
      aria-label={label}
      className={cn(
        "no-scrollbar flex max-w-full overflow-x-auto",
        variant === "underline" ? "gap-5 border-b border-border" : "w-fit gap-1 rounded-xl border border-border bg-surface-muted p-1",
        className,
      )}
    >
      {items.map((item, i) => {
        const active = item.value === value;
        return (
          <button
            key={item.value}
            ref={(el) => {
              refs.current[i] = el;
            }}
            id={`${id}-${item.value}`}
            role="tab"
            type="button"
            aria-selected={active}
            tabIndex={active ? 0 : -1}
            onKeyDown={(e) => onKey(e, i)}
            onClick={() => onChange(item.value)}
            className={cn(
              "inline-flex shrink-0 items-center gap-1.5 text-sm font-medium whitespace-nowrap transition-colors",
              variant === "underline"
                ? cn("-mb-px border-b-2 px-0.5 pb-2.5 pt-1", active ? "border-primary text-foreground" : "border-transparent text-muted hover:text-foreground")
                : cn("rounded-lg px-3 py-1.5", active ? "bg-surface text-foreground shadow-card" : "text-muted hover:text-foreground"),
            )}
          >
            {item.label}
            {item.count != null && (
              <span className={cn("rounded-full px-1.5 py-px text-[11px] tnum", active ? "bg-primary-soft text-primary" : "bg-surface-muted text-muted")}>{item.count}</span>
            )}
          </button>
        );
      })}
    </div>
  );
}
