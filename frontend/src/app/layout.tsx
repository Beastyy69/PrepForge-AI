import type { Metadata, Viewport } from "next";
import { Geist, Geist_Mono } from "next/font/google";
import { BackendKeepAlive } from "@/components/layout/backend-status";
import { MotionProvider } from "@/components/motion/motion-provider";
import { ToastProvider } from "@/components/ui/toast";
import { AuthProvider } from "@/lib/auth";
import { SessionProvider } from "@/lib/session";
import { THEME_SCRIPT } from "@/lib/theme-script";
import "./globals.css";

const geistSans = Geist({ variable: "--font-geist-sans", subsets: ["latin"] });
const geistMono = Geist_Mono({ variable: "--font-geist-mono", subsets: ["latin"] });

const SITE_URL = process.env.NEXT_PUBLIC_SITE_URL ?? "https://prepforge.ai";

export const metadata: Metadata = {
  metadataBase: new URL(SITE_URL),
  title: { default: "PrepForge AI — AI-powered exam preparation", template: "%s | PrepForge AI" },
  description:
    "PrepForge AI builds your study plan, generates practice questions, runs timed mock tests and pinpoints weak topics so you prepare for JEE, NEET, CAT, GATE, UPSC and placement exams with less guesswork.",
  applicationName: "PrepForge AI",
  keywords: ["exam preparation", "AI tutor", "mock tests", "JEE", "NEET", "CAT", "GATE", "UPSC", "study planner", "question bank"],
  openGraph: {
    type: "website",
    siteName: "PrepForge AI",
    title: "PrepForge AI — AI-powered exam preparation",
    description: "Personal study plans, AI practice, timed mocks and analytics that show exactly what to study next.",
    images: [{ url: "/brand/stacked-primary.png", width: 857, height: 515, alt: "PrepForge AI" }],
  },
  twitter: { card: "summary_large_image", title: "PrepForge AI", description: "AI-powered exam preparation." },
};

export const viewport: Viewport = {
  themeColor: [
    { media: "(prefers-color-scheme: light)", color: "#f6f7fb" },
    { media: "(prefers-color-scheme: dark)", color: "#0a0b10" },
  ],
};

export default function RootLayout({ children }: { children: React.ReactNode }) {
  return (
    <html lang="en" className={`${geistSans.variable} ${geistMono.variable} h-full antialiased`} suppressHydrationWarning>
      <head>
        {/* Sets data-theme before first paint so there is no light/dark flash. */}
        <script dangerouslySetInnerHTML={{ __html: THEME_SCRIPT }} />
      </head>
      <body className="min-h-full">
        <a href="#main" className="sr-only focus:not-sr-only focus:fixed focus:left-2 focus:top-2 focus:z-[100] focus:rounded-md focus:bg-surface focus:p-2 focus:shadow-pop">
          Skip to content
        </a>
        <BackendKeepAlive />
        <MotionProvider>
          <AuthProvider>
            <SessionProvider>
              <ToastProvider>{children}</ToastProvider>
            </SessionProvider>
          </AuthProvider>
        </MotionProvider>
      </body>
    </html>
  );
}
