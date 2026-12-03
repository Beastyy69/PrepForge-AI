"use client";

import { Bell, ChevronsLeft, ChevronsRight, CornerDownLeft, Menu, Monitor, Moon, Search, Sun, X } from "lucide-react";
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useCallback, useEffect, useId, useMemo, useRef, useState } from "react";
import { BrandIcon, BrandLogo } from "@/components/brand/brand-logo";
import { Kbd, Tooltip } from "@/components/ui";
import { type ThemePreference, useTheme } from "@/lib/theme";
import { cn } from "@/lib/utils";

export type NavItem = { href: string; label: string; icon: React.ComponentType<{ className?: string }>; badge?: string | number; external?: boolean; exact?: boolean };
export type NavGroup = { label?: string; items: NavItem[] };
export type SearchEntry = { label: string; href: string; group: string; hint?: string };

const COLLAPSE_KEY = "pf-sidebar-collapsed";

function isActive(pathname: string, item: NavItem) {
  if (item.exact) return pathname === item.href || pathname === `${item.href}/`;
  return pathname === item.href || pathname.startsWith(`${item.href}/`);
}

export function WorkspaceShell({
  nav,
  homeHref,
  areaLabel,
  topbarRight,
  sidebarFooter,
  searchEntries,
  searchPlaceholder = "Search…",
  children,
  tone = "light",
}: {
  nav: NavGroup[];
  homeHref: string;
  areaLabel?: string;
  topbarRight?: React.ReactNode;
  sidebarFooter?: (collapsed: boolean) => React.ReactNode;
  searchEntries: SearchEntry[];
  searchPlaceholder?: string;
  children: React.ReactNode;
  tone?: "light" | "dark";
}) {
  const pathname = usePathname();
  const [collapsed, setCollapsed] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);

  useEffect(() => {
    try {
      // eslint-disable-next-line react-hooks/set-state-in-effect -- restore the saved sidebar width after hydration
      setCollapsed(localStorage.getItem(COLLAPSE_KEY) === "1");
    } catch {
      /* ignore */
    }
  }, []);

  useEffect(() => {
    // eslint-disable-next-line react-hooks/set-state-in-effect -- close the drawer after navigating
    setMobileOpen(false);
  }, [pathname]);

  useEffect(() => {
    if (!mobileOpen) return;
    const onKey = (e: KeyboardEvent) => e.key === "Escape" && setMobileOpen(false);
    document.addEventListener("keydown", onKey);
    return () => document.removeEventListener("keydown", onKey);
  }, [mobileOpen]);

  function toggleCollapsed() {
    setCollapsed((c) => {
      try {
        localStorage.setItem(COLLAPSE_KEY, c ? "0" : "1");
      } catch {
        /* ignore */
      }
      return !c;
    });
  }

  const dark = tone === "dark";

  const sidebar = (isCollapsed: boolean, mobile = false) => (
    <div className={cn("flex h-full flex-col", dark ? "bg-navy-900 text-white" : "bg-surface")}>
      <div className={cn("flex h-16 shrink-0 items-center gap-2 border-b", dark ? "border-white/10" : "border-border", isCollapsed ? "justify-center px-2" : "justify-between px-4")}>
        <Link href={homeHref} className="flex min-w-0 items-center gap-2 rounded-md" aria-label="PrepForge AI home">
          {isCollapsed ? <BrandIcon className="h-8 w-8 rounded-lg" /> : <BrandLogo tone={dark ? "dark" : "auto"} className="h-6" />}
        </Link>
        {!isCollapsed && areaLabel && (
          <span className={cn("rounded-md px-1.5 py-0.5 text-[10px] font-semibold uppercase tracking-wider", dark ? "bg-white/10 text-[#c9f65b]" : "bg-primary-soft text-primary")}>{areaLabel}</span>
        )}
        {mobile && (
          <button type="button" onClick={() => setMobileOpen(false)} className="ml-auto rounded-md p-1.5 text-current opacity-70 hover:opacity-100" aria-label="Close navigation">
            <X className="h-5 w-5" />
          </button>
        )}
      </div>
      <nav aria-label="Workspace" className="scroll-thin min-h-0 flex-1 overflow-y-auto px-3 py-4">
        {nav.map((group, gi) => (
          <div key={gi} className={cn(gi > 0 && "mt-5")}>
            {group.label && !isCollapsed && (
              <p className={cn("mb-1.5 px-2.5 text-[11px] font-semibold uppercase tracking-[0.1em]", dark ? "text-white/35" : "text-muted/80")}>{group.label}</p>
            )}
            {group.label && isCollapsed && gi > 0 && <div className={cn("mx-2 mb-3 h-px", dark ? "bg-white/10" : "bg-border")} />}
            <ul className="space-y-0.5">
              {group.items.map((item) => {
                const active = isActive(pathname, item);
                const link = (
                  <Link
                    href={item.href}
                    aria-current={active ? "page" : undefined}
                    aria-label={isCollapsed ? item.label : undefined}
                    className={cn(
                      "group relative flex items-center gap-3 rounded-lg text-sm transition-colors",
                      isCollapsed ? "h-10 w-10 justify-center" : "px-2.5 py-2",
                      dark
                        ? active
                          ? "bg-white/10 font-medium text-white"
                          : "text-white/60 hover:bg-white/5 hover:text-white"
                        : active
                          ? "bg-primary-soft font-medium text-primary"
                          : "text-muted hover:bg-surface-muted hover:text-foreground",
                    )}
                  >
                    {active && !isCollapsed && <span aria-hidden className={cn("absolute -left-3 top-1.5 bottom-1.5 w-[3px] rounded-r-full", dark ? "bg-[#c9f65b]" : "bg-primary")} />}
                    <item.icon className="h-[18px] w-[18px] shrink-0" />
                    {!isCollapsed && <span className="min-w-0 flex-1 truncate">{item.label}</span>}
                    {item.badge != null && !isCollapsed && (
                      <span
                        className={cn(
                          "rounded-full px-1.5 py-px text-[11px] font-semibold tnum",
                          typeof item.badge === "number" ? (dark ? "bg-[#3559f5] text-white" : "bg-primary text-white") : dark ? "bg-white/10 text-white/70" : "bg-surface-muted text-muted",
                        )}
                      >
                        {item.badge}
                      </span>
                    )}
                    {item.badge != null && typeof item.badge === "number" && isCollapsed && <span className="absolute right-1.5 top-1.5 h-2 w-2 rounded-full bg-primary ring-2 ring-surface" />}
                  </Link>
                );
                return (
                  <li key={item.href} className={cn(isCollapsed && "flex justify-center")}>
                    {isCollapsed ? (
                      <Tooltip content={item.label} side="right">
                        {link}
                      </Tooltip>
                    ) : (
                      link
                    )}
                  </li>
                );
              })}
            </ul>
          </div>
        ))}
      </nav>
      {sidebarFooter && <div className={cn("shrink-0 border-t p-3", dark ? "border-white/10" : "border-border")}>{sidebarFooter(isCollapsed)}</div>}
      {!mobile && (
        <button
          type="button"
          onClick={toggleCollapsed}
          className={cn(
            "flex h-10 shrink-0 items-center gap-2 border-t px-4 text-xs font-medium transition-colors",
            dark ? "border-white/10 text-white/50 hover:text-white" : "border-border text-muted hover:text-foreground",
            isCollapsed && "justify-center px-0",
          )}
          aria-label={isCollapsed ? "Expand sidebar" : "Collapse sidebar"}
        >
          {isCollapsed ? <ChevronsRight className="h-4 w-4" /> : <ChevronsLeft className="h-4 w-4" />}
          {!isCollapsed && "Collapse"}
        </button>
      )}
    </div>
  );

  return (
    <div className="flex min-h-screen bg-background">
      <aside
        className={cn(
          "sticky top-0 hidden h-screen shrink-0 border-r transition-[width] duration-200 ease-out lg:block",
          dark ? "border-white/10" : "border-border",
          collapsed ? "w-[72px]" : "w-64",
        )}
      >
        {sidebar(collapsed)}
      </aside>

      {mobileOpen && (
        <div className="fixed inset-0 z-[60] lg:hidden" role="dialog" aria-modal="true" aria-label="Navigation">
          <div className="overlay-in absolute inset-0 bg-navy-950/50" onClick={() => setMobileOpen(false)} aria-hidden />
          <div className="slide-in-left absolute inset-y-0 left-0 w-[82%] max-w-72 shadow-pop">{sidebar(false, true)}</div>
        </div>
      )}

      <div className="flex min-w-0 flex-1 flex-col">
        <header className="sticky top-0 z-40 flex h-16 shrink-0 items-center gap-2 border-b border-border bg-surface/85 px-3 backdrop-blur-md sm:gap-3 sm:px-6">
          <button
            type="button"
            onClick={() => setMobileOpen(true)}
            className="grid h-9 w-9 place-items-center rounded-lg text-muted hover:bg-surface-muted hover:text-foreground lg:hidden"
            aria-label="Open navigation"
            aria-expanded={mobileOpen}
          >
            <Menu className="h-5 w-5" />
          </button>
          <GlobalSearch entries={searchEntries} placeholder={searchPlaceholder} />
          <div className="ml-auto flex items-center gap-1 sm:gap-1.5">
            {topbarRight}
          </div>
        </header>
        <main id="main" className="min-w-0 flex-1 px-4 py-6 sm:px-6 lg:px-8 lg:py-8">
          <div key={pathname} className="fade-in mx-auto max-w-[1400px]">
            {children}
          </div>
        </main>
      </div>
    </div>
  );
}

/* ------------------------------ Global search ------------------------------ */

function GlobalSearch({ entries, placeholder }: { entries: SearchEntry[]; placeholder: string }) {
  const router = useRouter();
  const [q, setQ] = useState("");
  const [open, setOpen] = useState(false);
  const [index, setIndex] = useState(0);
  const input = useRef<HTMLInputElement>(null);
  const box = useRef<HTMLDivElement>(null);
  const listId = useId();

  const results = useMemo(() => {
    const term = q.trim().toLowerCase();
    if (!term) return entries.filter((e) => e.group === "Pages").slice(0, 7);
    return entries.filter((e) => `${e.label} ${e.hint ?? ""} ${e.group}`.toLowerCase().includes(term)).slice(0, 9);
  }, [q, entries]);

  useEffect(() => {
    function onKey(e: KeyboardEvent) {
      if ((e.key === "k" && (e.metaKey || e.ctrlKey)) || (e.key === "/" && !(e.target instanceof HTMLInputElement) && !(e.target instanceof HTMLTextAreaElement))) {
        e.preventDefault();
        input.current?.focus();
        setOpen(true);
      }
    }
    function onDown(e: MouseEvent) {
      if (!box.current?.contains(e.target as Node)) setOpen(false);
    }
    document.addEventListener("keydown", onKey);
    document.addEventListener("mousedown", onDown);
    return () => {
      document.removeEventListener("keydown", onKey);
      document.removeEventListener("mousedown", onDown);
    };
  }, []);

  const go = useCallback(
    (href: string) => {
      setOpen(false);
      setQ("");
      input.current?.blur();
      router.push(href);
    },
    [router],
  );

  return (
    <div ref={box} className="relative w-full max-w-md">
      <Search className="pointer-events-none absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted" aria-hidden />
      <input
        ref={input}
        type="text"
        role="combobox"
        aria-expanded={open}
        aria-controls={listId}
        aria-autocomplete="list"
        aria-activedescendant={open && results[index] ? `${listId}-${index}` : undefined}
        aria-label="Search the workspace"
        value={q}
        placeholder={placeholder}
        onFocus={() => setOpen(true)}
        onChange={(e) => {
          setQ(e.target.value);
          setIndex(0);
          setOpen(true);
        }}
        onKeyDown={(e) => {
          if (e.key === "ArrowDown") {
            e.preventDefault();
            setIndex((i) => Math.min(i + 1, results.length - 1));
          } else if (e.key === "ArrowUp") {
            e.preventDefault();
            setIndex((i) => Math.max(i - 1, 0));
          } else if (e.key === "Enter" && results[index]) {
            e.preventDefault();
            go(results[index].href);
          } else if (e.key === "Escape") {
            setOpen(false);
            input.current?.blur();
          }
        }}
        className="h-10 w-full rounded-lg border border-border bg-surface-muted/60 pl-9 pr-14 text-sm placeholder:text-muted hover:border-border-strong focus:border-primary focus:bg-surface focus:outline-none focus:ring-2 focus:ring-primary/15"
      />
      <Kbd className="pointer-events-none absolute right-2.5 top-1/2 hidden -translate-y-1/2 sm:inline">Ctrl K</Kbd>
      {open && (
        <div className="pop-in absolute left-0 right-0 top-full z-50 mt-2 overflow-hidden rounded-xl border border-border bg-surface-raised shadow-pop sm:right-auto sm:w-[28rem]">
          <ul id={listId} role="listbox" aria-label="Search results" className="scroll-thin max-h-80 overflow-y-auto p-1.5">
            {results.length === 0 && <li className="px-3 py-6 text-center text-sm text-muted">No results for “{q}”</li>}
            {results.map((r, i) => (
              <li
                key={`${r.group}-${r.href}-${r.label}`}
                id={`${listId}-${i}`}
                role="option"
                aria-selected={i === index}
                onMouseEnter={() => setIndex(i)}
                onMouseDown={(e) => {
                  e.preventDefault();
                  go(r.href);
                }}
                className={cn("flex cursor-pointer items-center gap-3 rounded-lg px-3 py-2 text-sm", i === index && "bg-surface-muted")}
              >
                <span className="min-w-0 flex-1">
                  <span className="block truncate font-medium">{r.label}</span>
                  {r.hint && <span className="block truncate text-xs text-muted">{r.hint}</span>}
                </span>
                <span className="shrink-0 rounded bg-surface-muted px-1.5 py-0.5 text-[10px] font-medium uppercase tracking-wide text-muted">{r.group}</span>
                {i === index && <CornerDownLeft className="h-3.5 w-3.5 text-muted" aria-hidden />}
              </li>
            ))}
          </ul>
          <div className="flex items-center gap-3 border-t border-border bg-surface-muted/50 px-3 py-2 text-[11px] text-muted">
            <span>
              <Kbd>↑</Kbd> <Kbd>↓</Kbd> navigate
            </span>
            <span>
              <Kbd>Enter</Kbd> open
            </span>
            <span>
              <Kbd>Esc</Kbd> close
            </span>
          </div>
        </div>
      )}
    </div>
  );
}

/* --------------------------- Top bar building blocks --------------------------- */

export function ThemeToggle() {
  const { theme, setTheme } = useTheme();
  const order: ThemePreference[] = ["light", "dark", "system"];
  const Icon = theme === "dark" ? Moon : theme === "system" ? Monitor : Sun;
  const nextTheme = order[(order.indexOf(theme) + 1) % order.length];
  return (
    <Tooltip content={`Theme: ${theme} (switch to ${nextTheme})`} side="bottom">
      <button
        type="button"
        onClick={() => setTheme(nextTheme)}
        className="grid h-9 w-9 place-items-center rounded-lg text-muted hover:bg-surface-muted hover:text-foreground"
        aria-label={`Switch theme to ${nextTheme}`}
      >
        <Icon className="h-[18px] w-[18px]" />
      </button>
    </Tooltip>
  );
}

export type BellItem = { id: string; title: string; body?: string; time: string; read: boolean; href?: string };

export function NotificationBell({ items, onMarkAll, onOpenItem, viewAllHref }: { items: BellItem[]; onMarkAll: () => void; onOpenItem: (id: string) => void; viewAllHref: string }) {
  const [open, setOpen] = useState(false);
  const box = useRef<HTMLDivElement>(null);
  const router = useRouter();
  const unread = items.filter((i) => !i.read).length;

  useEffect(() => {
    if (!open) return;
    function onDown(e: MouseEvent) {
      if (!box.current?.contains(e.target as Node)) setOpen(false);
    }
    function onKey(e: KeyboardEvent) {
      if (e.key === "Escape") setOpen(false);
    }
    document.addEventListener("mousedown", onDown);
    document.addEventListener("keydown", onKey);
    return () => {
      document.removeEventListener("mousedown", onDown);
      document.removeEventListener("keydown", onKey);
    };
  }, [open]);

  return (
    <div ref={box} className="relative">
      <button
        type="button"
        onClick={() => setOpen((o) => !o)}
        aria-expanded={open}
        aria-label={`Notifications${unread ? `, ${unread} unread` : ""}`}
        className="relative grid h-9 w-9 place-items-center rounded-lg text-muted hover:bg-surface-muted hover:text-foreground"
      >
        <Bell className="h-[18px] w-[18px]" />
        {unread > 0 && <span className="absolute right-1.5 top-1.5 grid h-4 min-w-4 place-items-center rounded-full bg-primary px-1 text-[10px] font-semibold text-white ring-2 ring-surface tnum">{unread}</span>}
      </button>
      {open && (
        <div className="pop-in fixed inset-x-3 top-16 z-50 overflow-hidden rounded-xl border border-border bg-surface-raised shadow-pop sm:absolute sm:inset-x-auto sm:right-0 sm:top-full sm:mt-2 sm:w-96">
          <div className="flex items-center justify-between border-b border-border px-4 py-3">
            <p className="text-sm font-semibold">Notifications</p>
            <button type="button" onClick={onMarkAll} disabled={!unread} className="text-xs font-medium text-primary hover:underline disabled:text-muted disabled:no-underline">
              Mark all as read
            </button>
          </div>
          <ul className="scroll-thin max-h-96 divide-y divide-border overflow-y-auto">
            {items.slice(0, 6).map((n) => (
              <li key={n.id}>
                <button
                  type="button"
                  onClick={() => {
                    onOpenItem(n.id);
                    setOpen(false);
                    if (n.href) router.push(n.href);
                  }}
                  className="flex w-full gap-3 px-4 py-3 text-left hover:bg-surface-muted/60"
                >
                  <span className={cn("mt-1.5 h-2 w-2 shrink-0 rounded-full", n.read ? "bg-transparent" : "bg-primary")} aria-hidden />
                  <span className="min-w-0">
                    <span className={cn("block text-sm", !n.read && "font-medium")}>{n.title}</span>
                    {n.body && <span className="mt-0.5 line-clamp-2 block text-xs text-muted">{n.body}</span>}
                    <span className="mt-1 block text-[11px] text-muted">{n.time}</span>
                  </span>
                </button>
              </li>
            ))}
          </ul>
          <Link href={viewAllHref} onClick={() => setOpen(false)} className="block border-t border-border bg-surface-muted/40 px-4 py-2.5 text-center text-xs font-medium text-primary hover:bg-surface-muted">
            View all notifications
          </Link>
        </div>
      )}
    </div>
  );
}
