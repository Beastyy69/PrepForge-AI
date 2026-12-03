"use client";

import { ArrowDown, ArrowUp, ChevronsUpDown, Download, Lock } from "lucide-react";
import { useMemo, useState } from "react";
import { Badge, Button, EmptyState, LinkButton, SegmentedControl, useToast } from "@/components/ui";
import { can, type Permission, useSession } from "@/lib/session";
import { cn } from "@/lib/utils";

export type DateRange = "7d" | "30d" | "90d" | "12m";
export const RANGE_LABEL: Record<DateRange, string> = { "7d": "Last 7 days", "30d": "Last 30 days", "90d": "Last 90 days", "12m": "Last 12 months" };

export function DateRangePicker({ value, onChange }: { value: DateRange; onChange: (v: DateRange) => void }) {
  return (
    <SegmentedControl
      label="Date range"
      value={value}
      onChange={onChange}
      options={(Object.keys(RANGE_LABEL) as DateRange[]).map((r) => ({ value: r, label: r === "12m" ? "12M" : r.toUpperCase() }))}
    />
  );
}

/** Builds a CSV in the browser and downloads it. */
export function downloadCsv(filename: string, rows: Record<string, unknown>[]) {
  if (!rows.length) return;
  const headers = Object.keys(rows[0]);
  const esc = (v: unknown) => {
    const s = v == null ? "" : Array.isArray(v) ? v.join("; ") : String(v);
    return /[",\n]/.test(s) ? `"${s.replace(/"/g, '""')}"` : s;
  };
  const csv = [headers.join(","), ...rows.map((r) => headers.map((h) => esc(r[h])).join(","))].join("\n");
  const url = URL.createObjectURL(new Blob([csv], { type: "text/csv;charset=utf-8" }));
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  a.click();
  URL.revokeObjectURL(url);
}

export function ExportButton({ filename, rows, label = "Export CSV" }: { filename: string; rows: () => Record<string, unknown>[]; label?: string }) {
  const toast = useToast();
  return (
    <Button
      variant="secondary"
      onClick={() => {
        const data = rows();
        downloadCsv(filename, data);
        toast({ title: "Export ready", description: `${data.length} rows · ${filename}` });
      }}
    >
      <Download className="h-4 w-4" /> {label}
    </Button>
  );
}

/** Shows children only when the current admin role has the permission. */
export function AdminGate({ permission, children }: { permission: Permission; children: React.ReactNode }) {
  const { user } = useSession();
  if (can(user, permission)) return <>{children}</>;
  return (
    <EmptyState icon={Lock} title="You don't have access to this area" className="mt-10" action={<LinkButton href="/admin" variant="secondary">Back to overview</LinkButton>}>
      Your role doesn&apos;t include the <code className="rounded bg-surface-muted px-1 text-xs">{permission}</code> permission. Ask a super admin to update your role.
    </EmptyState>
  );
}

export function useCan(permission: Permission) {
  const { user } = useSession();
  return can(user, permission);
}

const STATUS_TONES: Record<string, "neutral" | "primary" | "success" | "warning" | "danger" | "accent"> = {
  Active: "success",
  Published: "success",
  Succeeded: "success",
  Live: "success",
  Resolved: "success",
  Sent: "success",
  Trialing: "primary",
  Scheduled: "primary",
  "In review": "warning",
  Pending: "warning",
  Invited: "primary",
  "Past due": "danger",
  Failed: "danger",
  Suspended: "danger",
  Urgent: "danger",
  High: "warning",
  Open: "primary",
  Draft: "neutral",
  Archived: "neutral",
  Inactive: "neutral",
  Cancelled: "neutral",
  Closed: "neutral",
  None: "neutral",
  Refunded: "neutral",
  "Partially refunded": "warning",
  Normal: "neutral",
  Low: "neutral",
};

export function StatusBadge({ status, className }: { status: string; className?: string }) {
  const tone = STATUS_TONES[status] ?? "neutral";
  return (
    <Badge tone={tone} className={cn("gap-1.5", className)}>
      <span
        className={cn(
          "h-1.5 w-1.5 rounded-full",
          tone === "success" ? "bg-success" : tone === "danger" ? "bg-danger" : tone === "warning" ? "bg-warning" : tone === "primary" ? "bg-primary" : "bg-muted",
        )}
        aria-hidden
      />
      {status}
    </Badge>
  );
}

/** Client-side table state: search, filters, sort, pagination and selection. */
export function useTable<T extends { id: string }>(
  rows: T[],
  {
    search,
    pageSize = 10,
    initialSort,
  }: { search: (row: T) => string; pageSize?: number; initialSort?: { key: keyof T; dir: "asc" | "desc" } },
) {
  const [query, setQuery] = useState("");
  const [filters, setFilters] = useState<Record<string, string>>({});
  const [sort, setSort] = useState(initialSort);
  const [page, setPage] = useState(1);
  const [selected, setSelected] = useState<Set<string>>(new Set());

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    let out = rows.filter((r) => {
      if (q && !search(r).toLowerCase().includes(q)) return false;
      for (const [k, v] of Object.entries(filters)) if (v && v !== "All" && String((r as Record<string, unknown>)[k]) !== v) return false;
      return true;
    });
    if (sort) {
      out = [...out].sort((a, b) => {
        const av = a[sort.key];
        const bv = b[sort.key];
        const cmp = typeof av === "number" && typeof bv === "number" ? av - bv : String(av).localeCompare(String(bv));
        return sort.dir === "asc" ? cmp : -cmp;
      });
    }
    return out;
  }, [rows, query, filters, sort, search]);

  const pageCount = Math.max(1, Math.ceil(filtered.length / pageSize));
  const current = Math.min(page, pageCount);
  const pageRows = filtered.slice((current - 1) * pageSize, current * pageSize);
  const allOnPage = pageRows.length > 0 && pageRows.every((r) => selected.has(r.id));
  const someOnPage = pageRows.some((r) => selected.has(r.id));

  return {
    query,
    setQuery: (v: string) => {
      setQuery(v);
      setPage(1);
    },
    filters,
    setFilter: (k: string, v: string) => {
      setFilters((f) => ({ ...f, [k]: v }));
      setPage(1);
    },
    clearFilters: () => {
      setFilters({});
      setQuery("");
      setPage(1);
    },
    sort,
    toggleSort: (key: keyof T) => setSort((s) => (s?.key === key ? { key, dir: s.dir === "asc" ? "desc" : "asc" } : { key, dir: "desc" })),
    page: current,
    setPage,
    pageCount,
    pageSize,
    filtered,
    pageRows,
    selected,
    toggle: (id: string) =>
      setSelected((s) => {
        const n = new Set(s);
        if (n.has(id)) n.delete(id);
        else n.add(id);
        return n;
      }),
    toggleAllOnPage: () =>
      setSelected((s) => {
        const n = new Set(s);
        if (allOnPage) pageRows.forEach((r) => n.delete(r.id));
        else pageRows.forEach((r) => n.add(r.id));
        return n;
      }),
    clearSelection: () => setSelected(new Set()),
    allOnPage,
    someOnPage,
  };
}

export function SortHeader<T>({ label, column, sort, onSort, className }: { label: string; column: keyof T; sort?: { key: keyof T; dir: "asc" | "desc" }; onSort: (k: keyof T) => void; className?: string }) {
  const active = sort?.key === column;
  const Icon = !active ? ChevronsUpDown : sort.dir === "asc" ? ArrowUp : ArrowDown;
  return (
    <th scope="col" aria-sort={active ? (sort.dir === "asc" ? "ascending" : "descending") : "none"} className={cn("whitespace-nowrap border-b border-border bg-surface-muted/60 px-4 py-2.5 text-left text-xs font-medium text-muted", className)}>
      <button type="button" onClick={() => onSort(column)} className={cn("inline-flex items-center gap-1 hover:text-foreground", active && "text-foreground")}>
        {label} <Icon className="h-3 w-3" />
      </button>
    </th>
  );
}

export function FilterSelect({ label, value, onChange, options, className }: { label: string; value: string; onChange: (v: string) => void; options: readonly string[]; className?: string }) {
  return (
    <select
      aria-label={label}
      value={value || "All"}
      onChange={(e) => onChange(e.target.value)}
      className={cn(
        "h-10 rounded-lg border bg-surface px-3 text-sm focus:border-primary focus:outline-none focus:ring-2 focus:ring-primary/20",
        value && value !== "All" ? "border-primary/50 text-foreground" : "border-border text-muted",
        className,
      )}
    >
      {options.map((o) => (
        <option key={o} value={o}>
          {o === "All" ? `${label}: All` : o}
        </option>
      ))}
    </select>
  );
}

export function BulkBar({ count, onClear, children }: { count: number; onClear: () => void; children: React.ReactNode }) {
  if (!count) return null;
  return (
    <div className="pop-in flex flex-wrap items-center gap-2 rounded-xl border border-primary/30 bg-primary-soft px-3 py-2 text-sm" role="region" aria-label="Bulk actions">
      <span className="font-medium tnum">{count} selected</span>
      <span className="h-4 w-px bg-border-strong" />
      {children}
      <button type="button" onClick={onClear} className="ml-auto text-xs font-medium text-muted hover:text-foreground">
        Clear selection
      </button>
    </div>
  );
}

export function inr(n: number, compact = false) {
  if (compact) {
    if (Math.abs(n) >= 1e7) return `₹${(n / 1e7).toFixed(2)} Cr`;
    if (Math.abs(n) >= 1e5) return `₹${(n / 1e5).toFixed(1)} L`;
  }
  return `₹${n.toLocaleString("en-IN")}`;
}

export function fmtDate(iso: string, withTime = false) {
  const d = new Date(iso.length === 10 ? `${iso}T00:00:00` : iso);
  return d.toLocaleString("en-IN", withTime ? { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" } : { day: "numeric", month: "short", year: "numeric" });
}
