import { clsx, type ClassValue } from "clsx";
import { twMerge } from "tailwind-merge";

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

export const CATEGORY_LABELS: Record<string, string> = {
  numerical_ability: "Numerical ability",
  quantitative_aptitude: "Quantitative aptitude",
  logical_reasoning: "Logical reasoning",
  verbal_ability: "Verbal ability",
  data_interpretation: "Data interpretation",
  programming_logic: "Programming logic",
  cs_fundamentals: "CS fundamentals",
  technical: "Technical interview",
  hr: "HR interview",
  behavioural: "Behavioural",
  managerial: "Managerial",
  ui_ux_design: "UI/UX design",
  general: "General",
};

export const OBJECTIVE_CATEGORIES = [
  "numerical_ability",
  "quantitative_aptitude",
  "logical_reasoning",
  "verbal_ability",
  "data_interpretation",
  "programming_logic",
  "cs_fundamentals",
  "ui_ux_design",
];

export const SOURCE_LABELS: Record<string, string> = {
  authentic: "Inspired by publicly documented interview themes",
  original_practice: "Original practice question",
  official_sample: "Official sample",
  ai_generated: "AI-generated practice",
  unverified: "User-reported, unverified",
};

export function label(map: Record<string, string>, key: string | null | undefined) {
  if (!key) return "";
  return map[key] ?? key.replace(/_/g, " ");
}

export function formatDuration(totalSeconds: number) {
  const s = Math.max(0, Math.floor(totalSeconds));
  const h = Math.floor(s / 3600);
  const m = Math.floor((s % 3600) / 60);
  const sec = s % 60;
  const mm = String(m).padStart(2, "0");
  const ss = String(sec).padStart(2, "0");
  return h ? `${h}:${mm}:${ss}` : `${mm}:${ss}`;
}

export function formatDate(value: string | null | undefined) {
  if (!value) return "-";
  return new Date(value).toLocaleString(undefined, { dateStyle: "medium", timeStyle: "short" });
}
