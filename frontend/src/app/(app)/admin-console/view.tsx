"use client";

import Link from "next/link";
import { usePathname, useRouter, useSearchParams } from "next/navigation";
import { CompaniesPanel } from "@/components/admin/companies-panel";
import { GeneratorHub } from "@/components/admin/generator-hub";
import { OverviewPanel } from "@/components/admin/overview-panel";
import { InterviewBankPanel } from "@/components/admin/interview-bank-panel";
import { PoolPanel } from "@/components/admin/pool-panel";
import { QuestionsPanel } from "@/components/admin/questions-panel";
import { ReportsPanel } from "@/components/admin/reports-panel";
import { ToolsPanel } from "@/components/admin/tools-panel";
import { UsersPanel } from "@/components/admin/users-panel";
import { Alert, PageHeader } from "@/components/ui";
import { useAuth } from "@/lib/auth";
import { cn } from "@/lib/utils";

const TABS = [
  { id: "overview", label: "Overview" },
  { id: "pool", label: "Question pool" },
  { id: "interview-bank", label: "Interview bank" },
  { id: "questions", label: "Questions" },
  { id: "reports", label: "Reports" },
  { id: "generator", label: "Generator" },
  { id: "companies", label: "Companies" },
  { id: "users", label: "Users" },
  { id: "tools", label: "Tools" },
] as const;
type TabId = (typeof TABS)[number]["id"];

export default function AdminPage() {
  const { user } = useAuth();
  const params = useSearchParams();
  const router = useRouter();
  const pathname = usePathname();
  const requested = params.get("tab");
  const tab: TabId = TABS.some((t) => t.id === requested) ? (requested as TabId) : "overview";

  if (user?.role !== "admin")
    return (
      <Alert tone="danger" title="Administrator access required">
        <p>
          This page is for admin accounts. <Link href="/admin/login" className="text-primary underline">Log in as an admin</Link>.
        </p>
      </Alert>
    );

  const open = (id: string) => router.replace(`${pathname}?tab=${id}`, { scroll: false });

  return (
    <>
      <PageHeader title="Admin dashboard" description="Everything an administrator manages: users, the question bank and pool, reports, generation and company patterns." />
      <nav aria-label="Admin sections" className="mb-6 overflow-x-auto">
        <ul className="flex min-w-max gap-1 border-b border-border">
          {TABS.map((t) => (
            <li key={t.id}>
              <button
                type="button"
                onClick={() => open(t.id)}
                aria-current={tab === t.id ? "page" : undefined}
                className={cn(
                  "-mb-px border-b-2 px-3 py-2 text-sm",
                  tab === t.id ? "border-primary font-medium text-primary" : "border-transparent text-muted hover:text-foreground",
                )}
              >
                {t.label}
              </button>
            </li>
          ))}
        </ul>
      </nav>
      {tab === "overview" && <OverviewPanel onOpen={open} />}
      {tab === "pool" && <PoolPanel />}
      {tab === "interview-bank" && <InterviewBankPanel />}
      {tab === "questions" && <QuestionsPanel />}
      {tab === "reports" && <div className="grid grid-cols-1 gap-4 lg:grid-cols-3 *:min-w-0"><ReportsPanel /></div>}
      {tab === "generator" && <GeneratorHub />}
      {tab === "companies" && <CompaniesPanel />}
      {tab === "users" && <UsersPanel />}
      {tab === "tools" && <ToolsPanel />}
    </>
  );
}
