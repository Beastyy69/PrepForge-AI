import { defineConfig, globalIgnores } from "eslint/config";
import nextVitals from "eslint-config-next/core-web-vitals";
import nextTs from "eslint-config-next/typescript";

const eslintConfig = defineConfig([
  ...nextVitals,
  ...nextTs,
  // Override default ignores of eslint-config-next.
  globalIgnores([
    // Default ignores of eslint-config-next:
    ".next/**",
    // Alternate dev-server build output (NEXT_DIST_DIR=.next-alt)
    ".next-*/**",
    "out/**",
    "build/**",
    "next-env.d.ts",
    // Vendored MediaPipe runtime copied from node_modules by scripts/copy-mediapipe.mjs
    "public/mediapipe/**",
  ]),
]);

export default eslintConfig;
