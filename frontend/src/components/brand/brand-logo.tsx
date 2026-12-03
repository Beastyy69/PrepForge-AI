/* eslint-disable @next/next/no-img-element -- static export serves brand PNGs as-is; plain <img> keeps exact artwork */
// Official PrepForge AI artwork from the supplied logo package (public/brand). Never redraw or recolour it.
import { cn } from "@/lib/utils";

type Tone = "auto" | "light" | "dark";

/**
 * Horizontal logo.
 * tone="light" -> Primary logo (blue mark, black wordmark) for light surfaces.
 * tone="dark"  -> White logo for dark surfaces.
 * tone="auto"  -> follows the app theme (data-theme on <html>).
 */
export function BrandLogo({ tone = "auto", className, priority }: { tone?: Tone; className?: string; priority?: boolean }) {
  const loading = priority ? "eager" : "lazy";
  const base = cn("h-7 w-auto select-none", className);
  if (tone === "light") return <img src="/brand/logo-primary.png" alt="PrepForge AI" width={909} height={166} className={base} loading={loading} />;
  if (tone === "dark") return <img src="/brand/logo-white.png" alt="PrepForge AI" width={909} height={166} className={base} loading={loading} />;
  return (
    <span className="inline-flex">
      <img src="/brand/logo-primary.png" alt="PrepForge AI" width={909} height={166} className={cn(base, "dark:hidden")} loading={loading} />
      <img src="/brand/logo-white.png" alt="PrepForge AI" width={909} height={166} className={cn(base, "hidden dark:block")} loading={loading} aria-hidden />
    </span>
  );
}

/** Brand mark only (the stepped "P"). Blue on light, white on dark unless a variant is forced. */
export function BrandMark({ variant = "auto", className }: { variant?: "auto" | "blue" | "white" | "lime"; className?: string }) {
  const base = cn("h-6 w-auto select-none", className);
  if (variant !== "auto") return <img src={`/brand/mark-${variant}.png`} alt="" aria-hidden width={400} height={300} className={base} />;
  return (
    <span className="inline-flex" aria-hidden>
      <img src="/brand/mark-blue.png" alt="" width={400} height={300} className={cn(base, "dark:hidden")} />
      <img src="/brand/mark-white.png" alt="" width={400} height={300} className={cn(base, "hidden dark:block")} />
    </span>
  );
}

/** App icon tile (blue rounded square with the mark). Used for collapsed sidebars and avatars of the AI tutor. */
export function BrandIcon({ className, variant = "primary" }: { className?: string; variant?: "primary" | "secondary" }) {
  return <img src={`/brand/icon-${variant}.png`} alt="" aria-hidden width={480} height={480} className={cn("h-8 w-8 select-none", className)} />;
}
