import type { Metadata } from "next";
import { Suspense } from "react";
import { UsersAdmin } from "@/components/admin-workspace/users";

export const metadata: Metadata = { title: "Users" };

export default function Page() {
  return (
    <Suspense>
      <UsersAdmin />
    </Suspense>
  );
}
