"use client";

import { usePathname } from "next/navigation";

/** The site footer shows on the home, help, about and contact pages only. */
export default function FooterGate({ children }: { children: React.ReactNode }) {
  return /^\/($|help(\/|$)|about$|contact$)/.test(usePathname()) ? children : null;
}
