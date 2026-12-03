import { Mail, MapPin } from "lucide-react";
import Link from "next/link";
import { BrandLogo } from "@/components/brand/brand-logo";

const COLUMNS = [
  { title: "Product", links: [["Features", "/features"], ["Pricing", "/pricing"], ["AI practice", "/features#ai-tutor"], ["Mock tests", "/features#mock-tests"], ["Analytics", "/features#analytics"]] },
  { title: "Exams", links: [["JEE Main", "/features#exams"], ["NEET UG", "/features#exams"], ["CAT", "/features#exams"], ["GATE", "/features#exams"], ["UPSC Prelims", "/features#exams"]] },
  { title: "Company", links: [["About", "/about"], ["Contact", "/contact"], ["For institutes", "/pricing#institution"], ["Careers", "/about#careers"]] },
  { title: "Account", links: [["Log in", "/login"], ["Start free", "/signup"], ["Admin console", "/admin/login"]] },
] as const;

export function MarketingFooter() {
  return (
    <footer className="relative overflow-hidden bg-navy-950 text-white">
      <div className="mx-auto max-w-7xl px-4 pb-10 pt-16 sm:px-6 lg:px-8">
        <div className="grid gap-12 lg:grid-cols-[1.3fr_2fr]">
          <div className="max-w-sm">
            <BrandLogo tone="dark" className="h-8" />
            <p className="mt-5 text-sm leading-relaxed text-white/60">
              AI-powered exam preparation for students who want a clear plan, honest feedback and measurable progress every week.
            </p>
            <ul className="mt-6 space-y-2 text-sm text-white/60">
              <li className="flex items-center gap-2">
                <Mail className="h-4 w-4 text-white/40" aria-hidden /> hello@prepforge.ai
              </li>
              <li className="flex items-center gap-2">
                <MapPin className="h-4 w-4 text-white/40" aria-hidden /> Baner, Pune, Maharashtra
              </li>
            </ul>
          </div>
          <div className="grid grid-cols-2 gap-8 sm:grid-cols-4">
            {COLUMNS.map((col) => (
              <div key={col.title}>
                <h2 className="text-xs font-semibold uppercase tracking-[0.14em] text-white/40">{col.title}</h2>
                <ul className="mt-4 space-y-2.5">
                  {col.links.map(([label, href]) => (
                    <li key={label}>
                      <Link href={href} className="text-sm text-white/70 transition-colors hover:text-white">
                        {label}
                      </Link>
                    </li>
                  ))}
                </ul>
              </div>
            ))}
          </div>
        </div>
        <div className="mt-14 flex flex-col gap-3 border-t border-white/10 pt-6 text-xs text-white/45 sm:flex-row sm:items-center sm:justify-between">
          <p>© 2026 PrepForge AI. All rights reserved.</p>
          <p className="max-w-xl sm:text-right">
            Practice questions are original or exam-pattern based. PrepForge AI is not affiliated with NTA, IIMs, IITs or UPSC.
          </p>
        </div>
      </div>
    </footer>
  );
}
