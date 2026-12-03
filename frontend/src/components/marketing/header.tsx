"use client";

import { ArrowRight, Menu, X } from "lucide-react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useState } from "react";
import { BrandLogo } from "@/components/brand/brand-logo";
import { LinkButton } from "@/components/ui";
import { useAuth } from "@/lib/auth";
import { GITHUB_URL } from "@/lib/site";
import { GithubIcon } from "@/components/brand/github-icon";
import { cn } from "@/lib/utils";

const LINKS = [
  { href: "/features", label: "Features" },
  { href: "/#how-it-works", label: "How it works" },
  { href: "/about", label: "About" },
];

export function MarketingHeader() {
  const pathname = usePathname();
  const { user } = useAuth();
  const [open, setOpen] = useState(false);
  const [scrolled, setScrolled] = useState(false);

  useEffect(() => {
    const onScroll = () => setScrolled(window.scrollY > 8);
    onScroll();
    window.addEventListener("scroll", onScroll, { passive: true });
    return () => window.removeEventListener("scroll", onScroll);
  }, []);

  useEffect(() => {
    // eslint-disable-next-line react-hooks/set-state-in-effect -- close the mobile menu after navigation
    setOpen(false);
  }, [pathname]);

  const home = user ? (user.role === "admin" ? "/admin" : "/dashboard") : null;

  return (
    <header
      className={cn(
        "sticky top-0 z-50 border-b transition-[background-color,border-color,box-shadow] duration-200",
        scrolled || open ? "border-white/10 bg-navy-950/90 shadow-[0_8px_24px_-12px_rgb(0_0_0/0.5)] backdrop-blur-md" : "border-transparent bg-navy-950",
      )}
    >
      <div className="mx-auto flex h-16 max-w-7xl items-center justify-between gap-6 px-4 sm:px-6 lg:px-8">
        <Link href="/" className="shrink-0 rounded-md" aria-label="PrepForge AI home">
          <BrandLogo tone="dark" className="h-7" priority />
        </Link>
        <nav aria-label="Primary" className="hidden items-center gap-1 md:flex">
          {LINKS.map((l) => {
            const active = pathname === l.href;
            return (
              <Link
                key={l.href}
                href={l.href}
                aria-current={active ? "page" : undefined}
                className={cn("rounded-lg px-3 py-2 text-sm font-medium transition-colors", active ? "text-white" : "text-white/65 hover:text-white")}
              >
                {l.label}
              </Link>
            );
          })}
        </nav>
        <div className="hidden items-center gap-2 md:flex">
          {home ? (
            <LinkButton href={home} size="sm" className="h-9">
              Open dashboard <ArrowRight className="h-4 w-4" />
            </LinkButton>
          ) : (
            <>
              <a href={GITHUB_URL} target="_blank" rel="noreferrer" aria-label="Source code on GitHub" className="grid h-9 w-9 place-items-center rounded-lg text-white/70 transition-colors hover:bg-white/10 hover:text-white">
                <GithubIcon className="h-[18px] w-[18px]" />
              </a>
              <Link href="/login" className="rounded-lg px-3 py-2 text-sm font-medium text-white/75 hover:text-white">
                Log in
              </Link>
              <LinkButton href="/register" size="sm" className="h-9">
                Get started
              </LinkButton>
            </>
          )}
        </div>
        <button
          type="button"
          className="grid h-10 w-10 place-items-center rounded-lg text-white hover:bg-white/10 md:hidden"
          aria-expanded={open}
          aria-controls="mobile-marketing-nav"
          aria-label={open ? "Close menu" : "Open menu"}
          onClick={() => setOpen((o) => !o)}
        >
          {open ? <X className="h-5 w-5" /> : <Menu className="h-5 w-5" />}
        </button>
      </div>
      {open && (
        <nav id="mobile-marketing-nav" aria-label="Mobile" className="fade-in border-t border-white/10 px-4 pb-5 pt-2 md:hidden">
          <ul className="space-y-1">
            {LINKS.map((l) => (
              <li key={l.href}>
                <Link href={l.href} className="block rounded-lg px-3 py-2.5 text-[15px] font-medium text-white/85 hover:bg-white/5">
                  {l.label}
                </Link>
              </li>
            ))}
            <li>
              <a href={GITHUB_URL} target="_blank" rel="noreferrer" className="flex items-center gap-2 rounded-lg px-3 py-2.5 text-[15px] font-medium text-white/85 hover:bg-white/5">
                <GithubIcon className="h-4 w-4" /> GitHub
              </a>
            </li>
          </ul>
          <div className="mt-4 grid grid-cols-2 gap-2">
            {home ? (
              <LinkButton href={home} className="col-span-2">
                Open dashboard
              </LinkButton>
            ) : (
              <>
                <LinkButton href="/login" variant="outline-dark">
                  Log in
                </LinkButton>
                <LinkButton href="/register">Get started</LinkButton>
              </>
            )}
          </div>
        </nav>
      )}
    </header>
  );
}
