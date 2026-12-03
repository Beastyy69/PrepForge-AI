// Legacy wrappers kept for the live placement-prep pages; they now render the official PrepForge AI artwork.
import { BrandLogo, BrandMark } from "@/components/brand/brand-logo";
import { cn } from "@/lib/utils";

export function LogoMark({ className }: { className?: string }) {
  return <BrandMark className={cn("h-6", className)} />;
}

/** Official horizontal logo, with an optional section label (e.g. "Admin"). */
export function Logo({ className, markClassName, suffix }: { className?: string; markClassName?: string; suffix?: string }) {
  return (
    <span className={cn("inline-flex items-center gap-2", className)}>
      <BrandLogo className={cn("h-6", markClassName && "h-6")} />
      {suffix && <span className="text-sm font-normal text-muted">· {suffix}</span>}
    </span>
  );
}
