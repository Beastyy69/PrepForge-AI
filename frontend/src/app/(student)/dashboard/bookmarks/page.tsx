import type { Metadata } from "next";
import { Suspense } from "react";
import { Bookmarks } from "@/components/student/bookmarks";

export const metadata: Metadata = { title: "Bookmarks" };

export default function Page() {
  return (
    <Suspense>
      <Bookmarks />
    </Suspense>
  );
}
