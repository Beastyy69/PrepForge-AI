import type { Metadata } from "next";
import { RequireRole } from "@/components/shell/require-role";
import { StudentShell } from "@/components/student/student-shell";
import { StudentStoreProvider } from "@/lib/mock/student-store";

export const metadata: Metadata = { title: { default: "Dashboard", template: "%s · Dashboard | PrepForge AI" }, robots: { index: false } };

export default function StudentLayout({ children }: { children: React.ReactNode }) {
  return (
    <RequireRole role="student">
      <StudentStoreProvider>
        <StudentShell>{children}</StudentShell>
      </StudentStoreProvider>
    </RequireRole>
  );
}
