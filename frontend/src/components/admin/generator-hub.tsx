"use client";

// Admin Generator tab: 3 alag generators - (1) question bank / assessments / companies, (2) coding DSA, (3) interview.

import { usePathname, useRouter, useSearchParams } from "next/navigation";
import { BookOpenCheck, Code2, MessagesSquare } from "lucide-react";
import { CodingGeneratorPanel } from "@/components/admin/coding-generator-panel";
import { GeneratorPanel } from "@/components/admin/generator-panel";
import { InterviewGeneratorPanel } from "@/components/admin/interview-generator-panel";
import { cn } from "@/lib/utils";

const KINDS = [
  { id: "bank", label: "Question bank · assessments · companies", short: "Question bank", icon: BookOpenCheck },
  { id: "coding", label: "Coding problems (DSA)", short: "Coding", icon: Code2 },
  { id: "interview", label: "Interview questions", short: "Interview", icon: MessagesSquare },
] as const;
type Kind = (typeof KINDS)[number]["id"];

export function GeneratorHub() {
  const params = useSearchParams();
  const router = useRouter();
  const pathname = usePathname();
  const requested = params.get("gen");
  const kind: Kind = KINDS.some((k) => k.id === requested) ? (requested as Kind) : "bank";

  function choose(id: Kind) {
    const next = new URLSearchParams(params.toString());
    next.set("gen", id);
    router.replace(`${pathname}?${next.toString()}`, { scroll: false });
  }

  return (
    <div className="space-y-4">
      <div role="tablist" aria-label="Generator" className="grid gap-2 sm:grid-cols-3">
        {KINDS.map(({ id, label, short, icon: Icon }) => (
          <button
            key={id}
            role="tab"
            type="button"
            aria-selected={kind === id}
            onClick={() => choose(id)}
            className={cn(
              "flex items-center gap-3 rounded-xl border px-4 py-3 text-left transition-colors",
              kind === id ? "border-primary bg-primary-soft text-primary" : "border-border bg-surface text-muted hover:border-primary/40 hover:text-foreground",
            )}
          >
            <Icon aria-hidden className="size-5 shrink-0" />
            <span>
              <span className="block text-sm font-semibold">{short}</span>
              <span className="block text-xs opacity-80">{label}</span>
            </span>
          </button>
        ))}
      </div>
      {kind === "bank" && <div className="grid grid-cols-1 gap-4 lg:grid-cols-3 *:min-w-0"><GeneratorPanel /></div>}
      {kind === "coding" && <CodingGeneratorPanel />}
      {kind === "interview" && <InterviewGeneratorPanel />}
    </div>
  );
}
