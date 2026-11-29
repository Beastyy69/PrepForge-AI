"use client";

import dynamic from "next/dynamic";
import { useSyncExternalStore } from "react";
import { Spinner } from "@/components/ui";

const MonacoLocal = dynamic(() => import("@/components/coding/monaco-local"), { ssr: false, loading: () => <Spinner label="Loading editor" /> });

function subscribe(cb: () => void) {
  const mq = window.matchMedia("(prefers-color-scheme: dark)");
  mq.addEventListener("change", cb);
  return () => mq.removeEventListener("change", cb);
}

/** Monaco editor, or a plain textarea when the user prefers it (screen readers, low-end devices). */
export function CodeEditor({
  language,
  value,
  onChange,
  plain,
  height = "420px",
}: {
  language: string;
  value: string;
  onChange: (v: string) => void;
  plain: boolean;
  height?: string;
}) {
  const dark = useSyncExternalStore(subscribe, () => window.matchMedia("(prefers-color-scheme: dark)").matches, () => false);
  if (plain) {
    return (
      <textarea
        aria-label="Code"
        spellCheck={false}
        value={value}
        onChange={(e) => onChange(e.target.value)}
        onKeyDown={(e) => {
          // Tab inserts spaces; Escape then Tab moves focus out (keyboard users are not trapped).
          if (e.key === "Tab" && !e.shiftKey && !e.currentTarget.dataset.escape) {
            e.preventDefault();
            const t = e.currentTarget;
            const { selectionStart: s, selectionEnd: end } = t;
            onChange(value.slice(0, s) + "    " + value.slice(end));
            requestAnimationFrame(() => t.setSelectionRange(s + 4, s + 4));
          }
          if (e.key === "Escape") e.currentTarget.dataset.escape = "1";
          else if (e.key !== "Tab") delete e.currentTarget.dataset.escape;
        }}
        style={{ height }}
        className="w-full rounded-md border border-border bg-surface p-3 font-mono text-sm"
      />
    );
  }
  return (
    <div className="overflow-hidden rounded-md border border-border">
      <MonacoLocal language={language} value={value} onChange={onChange} dark={dark} height={height} />
    </div>
  );
}
