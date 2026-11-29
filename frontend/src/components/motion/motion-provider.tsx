"use client";

import { MotionConfig } from "motion/react";

// Saare animations user ki "reduce motion" setting follow karein (accessibility).
export function MotionProvider({ children }: { children: React.ReactNode }) {
  return <MotionConfig reducedMotion="user">{children}</MotionConfig>;
}
