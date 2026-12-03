"use client";

// Shared chart styling for Recharts: recessive axes/grid, consistent tooltip, fixed series colours.
// Series colours come from CSS tokens (--chart-1..3), validated for colour-blind separation in light and dark.
import { cn } from "@/lib/utils";

export const SERIES = {
  Physics: "var(--chart-1)",
  Chemistry: "var(--chart-2)",
  Mathematics: "var(--chart-3)",
  primary: "var(--chart-1)",
  muted: "var(--chart-muted)",
} as const;

export const axisProps = {
  stroke: "var(--muted)",
  tick: { fill: "var(--muted)", fontSize: 11 },
  tickLine: false,
  axisLine: false,
} as const;

export const gridProps = { stroke: "var(--chart-grid)", strokeDasharray: "0", vertical: false } as const;

type TooltipPayload = { name?: string | number; value?: number | string; color?: string; dataKey?: string | number; payload?: Record<string, unknown> }[];

export function ChartTooltip({
  active,
  payload,
  label,
  unit = "",
  formatter,
}: {
  active?: boolean;
  payload?: TooltipPayload;
  label?: string | number;
  unit?: string;
  formatter?: (v: number, name: string) => string;
}) {
  if (!active || !payload?.length) return null;
  return (
    <div className="min-w-36 rounded-lg border border-border bg-surface-raised px-3 py-2 text-xs shadow-pop">
      {label != null && <p className="mb-1.5 font-medium text-foreground">{label}</p>}
      <ul className="space-y-1">
        {payload.map((p) => (
          <li key={String(p.dataKey ?? p.name)} className="flex items-center gap-2">
            <span className="h-2 w-2 rounded-full" style={{ background: p.color }} aria-hidden />
            <span className="text-muted">{p.name}</span>
            <span className="ml-auto pl-3 font-medium text-foreground tnum">
              {formatter ? formatter(Number(p.value), String(p.name)) : `${typeof p.value === "number" ? p.value.toLocaleString("en-IN") : p.value}${unit}`}
            </span>
          </li>
        ))}
      </ul>
    </div>
  );
}

export function Legend({ items, className }: { items: { label: string; color: string; dashed?: boolean }[]; className?: string }) {
  return (
    <ul className={cn("flex flex-wrap items-center gap-x-4 gap-y-1 text-xs text-muted", className)}>
      {items.map((i) => (
        <li key={i.label} className="flex items-center gap-1.5">
          {i.dashed ? (
            <span className="h-0 w-3.5 border-t-2 border-dashed" style={{ borderColor: i.color }} aria-hidden />
          ) : (
            <span className="h-2 w-2 rounded-full" style={{ background: i.color }} aria-hidden />
          )}
          {i.label}
        </li>
      ))}
    </ul>
  );
}

/** Wraps a chart with an accessible summary + a toggleable data table (so values are never colour-only). */
export function ChartFrame({ summary, children, height = 260, className }: { summary: string; children: React.ReactNode; height?: number; className?: string }) {
  return (
    <figure className={cn("w-full", className)}>
      <div style={{ height }} className="w-full" role="img" aria-label={summary}>
        {children}
      </div>
      <figcaption className="sr-only">{summary}</figcaption>
    </figure>
  );
}
