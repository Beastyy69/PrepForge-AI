import type { NextConfig } from "next";

// Browser calls /api/* on the same origin; Next.js proxies them to FastAPI.
// Same-origin means the httpOnly auth cookie works without CORS tricks.
const API_URL = process.env.API_URL ?? "http://127.0.0.1:8000";

const nextConfig: NextConfig = {
  // Optional: a second dev server (e.g. another preview) needs its own build folder.
  distDir: process.env.NEXT_DIST_DIR || ".next",
  cacheComponents: true,
  experimental: {
    // /api proxy wait time. Coding submits run several tests on the free Wandbox runner and can take
    // 30-60 s; the default (30 s) cut them off with a 500.
    proxyTimeout: 120_000,
  },
  partialPrefetching: true,
  turbopack: {
    rules: {
      "*.css": {
        loaders: ["@tailwindcss/turbopack"],
        as: "*.css",
      },
    },
  },
  async rewrites() {
    return [{ source: "/api/:path*", destination: `${API_URL}/:path*` }];
  },
};

export default nextConfig;
