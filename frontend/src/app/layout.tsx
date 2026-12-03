import type { Metadata, Viewport } from "next";
import { Geist, Geist_Mono } from "next/font/google";
import { BackendKeepAlive } from "@/components/layout/backend-status";
import { MotionProvider } from "@/components/motion/motion-provider";
import { Preloader } from "@/components/motion/preloader";
import { ToastProvider } from "@/components/ui/toast";
import { AuthProvider } from "@/lib/auth";
import { THEME_SCRIPT } from "@/lib/theme-script";
import "./globals.css";

const geistSans = Geist({ variable: "--font-geist-sans", subsets: ["latin"] });
const geistMono = Geist_Mono({ variable: "--font-geist-mono", subsets: ["latin"] });

const SITE_URL = process.env.NEXT_PUBLIC_SITE_URL ?? "http://localhost:3000";

export const metadata: Metadata = {
  metadataBase: new URL(SITE_URL),
  title: { default: "PrepForge AI — placement and interview practice", template: "%s | PrepForge AI" },
  description:
    "PrepForge AI is a free, open-source placement and interview practice platform built as a portfolio project: company-style question banks, timed aptitude tests, coding practice, AI mock interviews and progress analytics.",
  applicationName: "PrepForge AI",
  keywords: ["placement preparation", "interview practice", "aptitude test", "coding practice", "AI mock interview", "resume review", "campus placement"],
  openGraph: {
    type: "website",
    siteName: "PrepForge AI",
    title: "PrepForge AI — placement and interview practice",
    description: "Company-style aptitude tests, coding practice and AI mock interviews with follow-up questions.",
    images: [{ url: "/brand/stacked-primary.png", width: 857, height: 515, alt: "PrepForge AI" }],
  },
  twitter: { card: "summary_large_image", title: "PrepForge AI", description: "Free, open-source placement and interview practice platform — a portfolio project." },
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
          <Preloader />
          <AuthProvider>
            <ToastProvider>{children}</ToastProvider>
          </AuthProvider>
        </MotionProvider>
      </body>
    </html>
  );
}
