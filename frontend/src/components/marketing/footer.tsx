import Link from "next/link";
import { BrandLogo } from "@/components/brand/brand-logo";
import { GITHUB_URL } from "@/lib/site";
import { GithubIcon } from "@/components/brand/github-icon";

const COLUMNS = [
  { title: "Product", links: [["Features", "/features"], ["Assessments", "/features#assessments"], ["Coding", "/features#coding"], ["Mock interviews", "/features#interviews"]] },
  { title: "Get started", links: [["Create account", "/register"], ["Log in", "/login"], ["Admin log in", "/admin/login"], ["How it works", "/#how-it-works"]] },
  { title: "Project", links: [["About", "/about"], ["Tech stack", "/about#stack"], ["Source code", GITHUB_URL]] },
] as const;

export function MarketingFooter() {
  return (
    <footer className="relative overflow-hidden bg-navy-950 text-white">
      <div className="mx-auto max-w-7xl px-4 pb-10 pt-16 sm:px-6 lg:px-8">
        <div className="grid gap-12 lg:grid-cols-[1.3fr_2fr]">
          <div className="max-w-sm">
            <BrandLogo tone="dark" className="h-8" />
            <p className="mt-5 text-sm leading-relaxed text-white/60">
              A free, open-source placement and interview practice platform built as a portfolio project. No payments, no ads, no tracking.
            </p>
            <a href={GITHUB_URL} target="_blank" rel="noreferrer" className="mt-6 inline-flex items-center gap-2 rounded-lg border border-white/10 bg-white/5 px-3 py-2 text-sm text-white/80 transition-colors hover:border-white/25 hover:text-white">
              <GithubIcon className="h-4 w-4" /> Star it on GitHub
            </a>
          </div>
          <div className="grid grid-cols-2 gap-8 sm:grid-cols-3">
            {COLUMNS.map((col) => (
              <div key={col.title}>
                <h2 className="text-xs font-semibold uppercase tracking-[0.14em] text-white/40">{col.title}</h2>
                <ul className="mt-4 space-y-2.5">
                  {col.links.map(([label, href]) => (
                    <li key={label}>
                      {href.startsWith("http") ? (
                        <a href={href} target="_blank" rel="noreferrer" className="text-sm text-white/70 transition-colors hover:text-white">
                          {label}
                        </a>
                      ) : (
                        <Link href={href} className="text-sm text-white/70 transition-colors hover:text-white">
                          {label}
                        </Link>
                      )}
                    </li>
                  ))}
                </ul>
              </div>
            ))}
          </div>
        </div>
        <div className="mt-14 flex flex-col gap-3 border-t border-white/10 pt-6 text-xs text-white/45 sm:flex-row sm:items-center sm:justify-between">
          <p>PrepForge AI · portfolio project</p>
          <p className="max-w-xl sm:text-right">Practice questions are of the same type as publicly documented company tests, never real past papers. Not affiliated with any company named.</p>
        </div>
      </div>
    </footer>
  );
}
