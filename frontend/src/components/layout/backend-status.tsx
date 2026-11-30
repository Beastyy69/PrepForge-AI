"use client";

// Backend jaag raha hai ya so raha hai? Render free plan ~15 min idle ke baad server sula deta hai.
// - BackendKeepAlive: website khulte hi backend ko jagata hai, aur jab tak tab khula (aur dikh raha) hai,
//   har 4 min ping karta hai taaki backend sone na paye.
// - BackendStatus: chhota indicator. Server soya mila to KHUD jagana shuru karta hai (button dabane ki zarurat
//   nahi); button sirf dobara try karne ke liye hai.

import { Power, RefreshCw } from "lucide-react";
import { useCallback, useEffect, useRef, useState } from "react";
import { cn } from "@/lib/utils";

type State = "checking" | "online" | "offline" | "waking";

const PING_TIMEOUT_MS = 20_000; // one attempt; a cold Render start holds the request open
const WAKE_DEADLINE_MS = 120_000; // give up after 2 minutes
const RETRY_GAP_MS = 3_000;
const KEEP_ALIVE_MS = 4 * 60_000; // well under Render's ~15 min idle timeout

async function ping(signal?: AbortSignal): Promise<boolean> {
  const timeout = AbortSignal.timeout(PING_TIMEOUT_MS);
  const combined = signal ? AbortSignal.any([signal, timeout]) : timeout;
  try {
    const res = await fetch("/api/health", { cache: "no-store", signal: combined });
    if (!res.ok) return false;
    const data = await res.json().catch(() => null);
    return data?.status === "ok";
  } catch {
    return false;
  }
}

/** Pings until the backend answers or the deadline passes. */
async function wakeUntilOnline(signal: AbortSignal): Promise<boolean> {
  const started = Date.now();
  while (!signal.aborted && Date.now() - started < WAKE_DEADLINE_MS) {
    if (await ping(signal)) return true;
    await new Promise((r) => setTimeout(r, RETRY_GAP_MS));
  }
  return false;
}

/** Mounted once in the root layout: wakes the backend on page load and keeps it awake while the site is open. */
export function BackendKeepAlive() {
  useEffect(() => {
    const ctrl = new AbortController();
    let last = 0;
    const beat = () => {
      if (document.visibilityState !== "visible" || Date.now() - last < 30_000) return;
      last = Date.now();
      void wakeUntilOnline(ctrl.signal);
    };
    beat();
    const timer = setInterval(beat, KEEP_ALIVE_MS);
    document.addEventListener("visibilitychange", beat); // coming back to the tab wakes it straight away
    return () => {
      ctrl.abort();
      clearInterval(timer);
      document.removeEventListener("visibilitychange", beat);
    };
  }, []);
  return null;
}

export function BackendStatus({
  className,
  onOnline,
  compact = false,
}: {
  className?: string;
  /** Called once the backend answers after a wake-up. */
  onOnline?: () => void;
  compact?: boolean;
}) {
  const [state, setState] = useState<State>("checking");
  const [elapsed, setElapsed] = useState(0);
  const abortRef = useRef<AbortController | null>(null);
  const onOnlineRef = useRef(onOnline);
  useEffect(() => {
    onOnlineRef.current = onOnline;
  }, [onOnline]);

  const wake = useCallback(async () => {
    abortRef.current?.abort();
    const ctrl = new AbortController();
    abortRef.current = ctrl;
    setState("waking");
    setElapsed(0);
    const started = Date.now();
    const tick = setInterval(() => setElapsed(Math.round((Date.now() - started) / 1000)), 1000);
    try {
      const ok = await wakeUntilOnline(ctrl.signal);
      if (ctrl.signal.aborted) return;
      setState(ok ? "online" : "offline");
      if (ok) onOnlineRef.current?.();
    } finally {
      clearInterval(tick);
    }
  }, []);

  // First check on mount; if the server is asleep, start waking it automatically.
  useEffect(() => {
    const ctrl = new AbortController();
    abortRef.current = ctrl;
    ping(ctrl.signal).then((ok) => {
      if (ctrl.signal.aborted) return;
      if (ok) setState("online");
      else void wake();
    });
    return () => abortRef.current?.abort();
  }, [wake]);

  const dot = {
    checking: "bg-muted animate-pulse",
    online: "bg-emerald-500",
    offline: "bg-red-500",
    waking: "bg-amber-500 animate-pulse",
  }[state];

  const label = {
    checking: "Checking server…",
    online: "Server online",
    offline: "Server not responding",
    waking: `Waking server… ${elapsed}s`,
  }[state];

  return (
    <div
      className={cn("flex items-center gap-2 text-xs text-muted", compact ? "px-3" : "justify-between", className)}
      role="status"
      aria-live="polite"
    >
      <span className="flex items-center gap-2">
        <span className={cn("h-2 w-2 rounded-full", dot)} aria-hidden />
        {label}
      </span>
      {(state === "online" || state === "offline") && (
        <button
          type="button"
          onClick={wake}
          className="ml-auto inline-flex items-center gap-1 rounded-md border border-border px-2 py-1 font-medium text-foreground hover:bg-surface-muted"
          title={state === "online" ? "Ping the server again" : "Try waking the server again"}
        >
          {state === "online" ? <RefreshCw className="h-3 w-3" aria-hidden /> : <Power className="h-3 w-3" aria-hidden />}
          {state === "online" ? "Ping" : "Try again"}
        </button>
      )}
    </div>
  );
}
