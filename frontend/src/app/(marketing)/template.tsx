"use client";

import { motion } from "motion/react";

/** Smooth fade between marketing pages (templates re-mount on every navigation). */
export default function MarketingTemplate({ children }: { children: React.ReactNode }) {
  return (
    <motion.div initial={{ opacity: 0, y: 12 }} animate={{ opacity: 1, y: 0 }} transition={{ duration: 0.5, ease: [0.22, 1, 0.36, 1] }}>
      {children}
    </motion.div>
  );
}
