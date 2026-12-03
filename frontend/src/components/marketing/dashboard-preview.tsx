import { BarChart3, BookOpen, Building2, CheckCircle2, Code2, LayoutDashboard, MessagesSquare, Sparkles, Timer } from "lucide-react";
import { BrandMark } from "@/components/brand/brand-logo";

/** Static, decorative product illustration for the marketing hero (built in HTML so it stays crisp at any size). */
export function DashboardPreview() {
  const bars = [42, 50, 48, 58, 63, 61, 72];
  return (
    <div aria-hidden className="relative select-none">
      <div className="absolute -inset-x-8 -top-10 bottom-0 rounded-[40px] bg-[radial-gradient(ellipse_at_top,rgb(53_89_245/0.35),transparent_65%)] blur-2xl" />
      <div className="relative overflow-hidden rounded-2xl border border-white/10 bg-[#0f1220] shadow-[0_40px_120px_-30px_rgb(0_0_0/0.8)] ring-1 ring-white/5">
        {/* window chrome */}
        <div className="flex items-center gap-2 border-b border-white/10 bg-white/[0.03] px-4 py-2.5">
          <span className="h-2.5 w-2.5 rounded-full bg-white/15" />
          <span className="h-2.5 w-2.5 rounded-full bg-white/15" />
          <span className="h-2.5 w-2.5 rounded-full bg-white/15" />
          <span className="ml-3 hidden rounded-md bg-white/5 px-3 py-0.5 text-[11px] text-white/40 sm:inline">prepforge · dashboard (illustration)</span>
        </div>
        <div className="flex">
          {/* sidebar */}
          <div className="hidden w-44 shrink-0 border-r border-white/10 p-3 md:block">
            <div className="mb-4 flex items-center gap-2 px-1.5">
              <BrandMark variant="white" className="h-4" />
              <span className="text-[11px] font-semibold text-white/80">PrepForge AI</span>
            </div>
            {[
              [LayoutDashboard, "Dashboard", true],
              [BookOpen, "Question bank"],
              [Building2, "Companies"],
              [Timer, "Assessments"],
              [Code2, "Coding"],
              [MessagesSquare, "Mock interviews"],
              [BarChart3, "Analytics"],
            ].map(([Icon, label, active]) => {
              const I = Icon as typeof LayoutDashboard;
              return (
                <div key={label as string} className={`mb-0.5 flex items-center gap-2 rounded-md px-2 py-1.5 text-[11px] ${active ? "bg-[#3559f5] text-white" : "text-white/50"}`}>
                  <I className="h-3.5 w-3.5" />
                  {label as string}
                </div>
              );
            })}
          </div>
          {/* main */}
          <div className="min-w-0 flex-1 p-4 sm:p-5">
            <div className="flex items-end justify-between gap-3">
              <div>
                <p className="text-[11px] text-white/45">Placement prep</p>
                <p className="mt-0.5 text-sm font-semibold text-white sm:text-base">Welcome back</p>
              </div>
              <div className="flex items-center gap-1.5 rounded-full bg-white/5 px-2.5 py-1 text-[11px] text-white/70">
                <Code2 className="h-3.5 w-3.5 text-[#c9f65b]" /> Python · C++ · Java
              </div>
            </div>

            <div className="mt-4 grid grid-cols-3 gap-3">
              {[
                ["Timed tests", "Aptitude"],
                ["Coding", "100 problems"],
                ["Interviews", "AI follow-ups"],
              ].map(([k, v]) => (
                <div key={k} className="rounded-xl border border-white/10 bg-white/[0.03] p-3">
                  <p className="text-[11px] text-white/45">{k}</p>
                  <p className="mt-1 text-xs font-semibold text-white sm:text-sm">{v}</p>
                </div>
              ))}
            </div>

            <div className="mt-3 grid gap-3 sm:grid-cols-2">
              <div className="rounded-xl border border-white/10 bg-white/[0.03] p-3">
                <p className="text-[11px] text-white/45">Aptitude score trend</p>
                <div className="mt-3 flex h-16 items-end gap-1.5">
                  {bars.map((h, i) => (
                    <div key={i} className="flex-1 rounded-t-[3px]" style={{ height: `${h}%`, background: i === bars.length - 1 ? "#3559f5" : "rgb(255 255 255 / 0.12)" }} />
                  ))}
                </div>
              </div>
              <div className="rounded-xl border border-white/10 bg-white/[0.03] p-3">
                <p className="text-[11px] text-white/45">Weak topics</p>
                {[
                  ["Time and work", false],
                  ["Probability", false],
                  ["DBMS normalisation", true],
                ].map(([t, done]) => (
                  <div key={t as string} className="mt-2 flex items-center gap-2 text-[11px] text-white/75">
                    <CheckCircle2 className={`h-3.5 w-3.5 ${done ? "text-[#c9f65b]" : "text-white/25"}`} />
                    <span className={done ? "text-white/45 line-through" : ""}>{t as string}</span>
                  </div>
                ))}
              </div>
            </div>
            <div className="mt-3 rounded-xl border border-[#3559f5]/40 bg-[linear-gradient(135deg,rgb(53_89_245/0.25),rgb(53_89_245/0.05))] p-3">
              <p className="flex items-center gap-1.5 text-[11px] font-medium text-white">
                <Sparkles className="h-3.5 w-3.5 text-[#c9f65b]" /> Next step
              </p>
              <p className="mt-1.5 text-[11px] leading-relaxed text-white/70">Take a company-style aptitude test, then a technical mock interview based on your resume.</p>
              <div className="mt-2 inline-flex rounded-md bg-white px-2 py-1 text-[10px] font-semibold text-[#101116]">Start test</div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
