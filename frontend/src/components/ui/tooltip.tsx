"use client";

import { useId, useState } from "react";
import { cn } from "@/lib/utils";

/** Lightweight tooltip: shows on hover and keyboard focus, described-by for screen readers. */
export function Tooltip({
  content,
  children,
  side = "top",
  className,
}: {
  content: React.ReactNode;
  children: React.ReactElement;
  side?: "top" | "bottom" | "right" | "left";
  className?: string;
}) {
  const [open, setOpen] = useState(false);
  const id = useId();
  const pos = {
    top: "bottom-full left-1/2 mb-2 -translate-x-1/2",
    bottom: "top-full left-1/2 mt-2 -translate-x-1/2",
    right: "left-full top-1/2 ml-2 -translate-y-1/2",
    left: "right-full top-1/2 mr-2 -translate-y-1/2",
  }[side];
  return (
    <span
      className={cn("relative inline-flex", className)}
      onMouseEnter={() => setOpen(true)}
      onMouseLeave={() => setOpen(false)}
      onFocus={() => setOpen(true)}
      onBlur={() => setOpen(false)}
      onKeyDown={(e) => e.key === "Escape" && setOpen(false)}
      aria-describedby={open ? id : undefined}
    >
      {children}
      {open && (
        <span
          id={id}
          role="tooltip"
          className={cn(
            "pop-in pointer-events-none absolute z-[95] w-max max-w-60 rounded-md bg-brand-black px-2 py-1 text-xs font-medium text-white shadow-pop dark:bg-[#272b38]",
            pos,
          )}
        >
          {content}
        </span>
      )}
    </span>
  );
}
