// PrepForge AI ka logo: navy tile, safed "P" aur amber "upar ja raha" arrow (progress).
// Same drawing src/app/icon.svg (browser tab) me bhi hai; src/app/apple-icon.png (180x180) usi se bana hai.
import { cn } from "@/lib/utils";

export function LogoMark({ className }: { className?: string }) {
  return (
    <svg viewBox="0 0 64 64" aria-hidden className={cn("h-8 w-8 shrink-0", className)}>
      <rect width="64" height="64" rx="14" fill="#1f3b73" />
      <path d="M21 15V50M21 15H31A9 9 0 0 1 31 33H21" fill="none" stroke="#ffffff" strokeWidth="7"
        strokeLinecap="round" strokeLinejoin="round" />
      <path d="M36 50L50 36M43 36H50V43" fill="none" stroke="#f5b544" strokeWidth="5"
        strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}

/** Logo mark + "PrepForge AI" wordmark. */
export function Logo({ className, markClassName, suffix }: { className?: string; markClassName?: string; suffix?: string }) {
  return (
    <span className={cn("inline-flex items-center gap-2 font-semibold tracking-tight", className)}>
      <LogoMark className={markClassName} />
      <span>
        PrepForge <span className="text-primary">AI</span>
        {suffix && <span className="font-normal text-muted"> · {suffix}</span>}
      </span>
    </span>
  );
}
