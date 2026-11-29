"use client";

import { useEffect, useRef, useState } from "react";
import { cn, formatDuration } from "@/lib/utils";

/**
 * Displays a countdown that starts from the server's remaining seconds.
 * The server is the source of truth: when this reaches 0 we call onExpire,
 * which re-fetches state from the server (the server decides what happened).
 */
export function Countdown({
  seconds,
  label,
  onExpire,
  syncKey,
}: {
  seconds: number;
  label: string;
  onExpire?: () => void;
  syncKey: string;
}) {
  const [left, setLeft] = useState(seconds);
  const deadline = useRef(0); // set in the effect below (Date.now is impure during render)
  const fired = useRef(false);

  useEffect(() => {
    deadline.current = Date.now() + seconds * 1000;
    fired.current = false;
    // eslint-disable-next-line react-hooks/set-state-in-effect -- resync with server value
    setLeft(seconds);
  }, [seconds, syncKey]);

  useEffect(() => {
    const id = setInterval(() => {
      const remaining = Math.max(0, Math.round((deadline.current - Date.now()) / 1000));
      setLeft(remaining);
      if (remaining === 0 && !fired.current) {
        fired.current = true;
        onExpire?.();
      }
    }, 500);
    return () => clearInterval(id);
  }, [onExpire]);

  const urgent = left <= 60;
  return (
    <div className={cn("rounded-md border px-3 py-1.5 text-center", urgent ? "border-danger text-danger" : "border-border")}>
      <p className="text-[11px] uppercase tracking-wide text-muted">{label}</p>
      {/* Announce only at minute boundaries / last minute to avoid screen-reader spam */}
      <p className="font-mono text-lg font-semibold tabular-nums" aria-hidden>{formatDuration(left)}</p>
      <span className="sr-only" aria-live="polite">
        {left % 60 === 0 || (urgent && left % 15 === 0) ? `${label}: ${Math.ceil(left / 60)} minutes left` : ""}
      </span>
    </div>
  );
}
