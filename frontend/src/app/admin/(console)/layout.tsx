import type { Metadata } from "next";
import { AdminShell } from "@/components/admin-workspace/admin-shell";
import { RequireRole } from "@/components/shell/require-role";

export const metadata: Metadata = { title: { default: "Admin", template: "%s · Admin | PrepForge AI" }, robots: { index: false } };

export default function AdminLayout({ children }: { children: React.ReactNode }) {
  return (
    <RequireRole role="admin">
      <AdminShell>{children}</AdminShell>
    </RequireRole>
  );
}
