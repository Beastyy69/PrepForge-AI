import type { NextConfig } from "next";

// Production build = fully static site (`output: "export"` -> plain HTML/CSS/JS in out/), served by a
// Render Static Site. The browser still calls /api/* on the same origin: in production Render's rewrite rule
// forwards it to FastAPI (render.yaml), in development the rewrite below does. Same origin means the
// httpOnly auth cookie works without CORS tricks.
const API_URL = process.env.API_URL ?? "http://127.0.0.1:8000";
const isBuild = process.env.NODE_ENV === "production";

const nextConfig: NextConfig = {
  // Optional: a second dev server (e.g. another preview) needs its own build folder.
  distDir: process.env.NEXT_DIST_DIR || ".next",
  output: isBuild ? "export" : undefined,
  // Static hosting has no image optimizer: images are served as they are.
  images: { unoptimized: true },
  // /assessments/attempt -> /assessments/attempt/index.html, so any static host finds the page.
  // Build only: in dev it would also redirect /api/... calls.
  trailingSlash: isBuild,
  experimental: {
    // Dev /api proxy wait time. Coding submits run several tests on the free Wandbox runner and can take
    // 30-60 s; the default (30 s) cut them off with a 500.
    proxyTimeout: 120_000,
  },
  turbopack: {
    rules: {
      "*.css": {
        loaders: ["@tailwindcss/turbopack"],
        as: "*.css",
      },
    },
  },
  // Dev only: static export has no server, so there are no rewrites in the build.
  ...(isBuild ? {} : {
    async rewrites() {
      return [{ source: "/api/:path*", destination: `${API_URL}/:path*` }];
    },
  }),
};

export default nextConfig;
