"use client";

// Loads Monaco from the local monaco-editor package (no CDN). Imported only via
// next/dynamic with ssr:false because Monaco needs `window`.
import Editor, { loader } from "@monaco-editor/react";
import * as monaco from "monaco-editor";

declare global {
  interface Window {
    MonacoEnvironment?: { getWorker: (id: string, label: string) => Worker };
  }
}

window.MonacoEnvironment = {
  getWorker() {
    return new Worker(new URL("monaco-editor/editor/editor.worker.start.js", import.meta.url), { type: "module" });
  },
};
loader.config({ monaco });

const LANGS: Record<string, string> = { python: "python", c: "c", cpp: "cpp", java: "java" };

export default function MonacoLocal({
  language,
  value,
  onChange,
  dark,
  height = "420px",
}: {
  language: string;
  value: string;
  onChange: (v: string) => void;
  dark: boolean;
  height?: string;
}) {
  return (
    <Editor
      height={height}
      language={LANGS[language] ?? "plaintext"}
      value={value}
      theme={dark ? "vs-dark" : "vs"}
      onChange={(v) => onChange(v ?? "")}
      options={{ minimap: { enabled: false }, fontSize: 14, scrollBeyondLastLine: false, tabSize: 4, ariaLabel: "Code editor" }}
    />
  );
}
