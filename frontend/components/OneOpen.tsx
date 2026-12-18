"use client";

import { useEffect } from "react";

/**
 * Only one dropdown open at a time on the public and student pages: when a visitor opens a <details>, every
 * other open <details> at the same level closes (exam rows with exam rows, sections inside one exam with each
 * other). It reacts only to the visitor's own clicks, so rows a page opens by itself (the student's own exam,
 * every row while searching) stay as rendered. Admin pages, and anything inside [data-multi-open], keep
 * the browser's normal behaviour.
 */
export default function OneOpen() {
  useEffect(() => {
    const onClick = (e: MouseEvent) => {
      const summary = (e.target as Element | null)?.closest?.("summary");
      const details = summary?.parentElement;
      if (!(details instanceof HTMLDetailsElement) || details.open) return; // only when it is about to open
      if (window.location.pathname.startsWith("/admin") || details.closest("[data-multi-open]")) return;
      const level = details.parentElement?.closest("details") ?? null;
      const scope = level ?? document.querySelector("main") ?? document.body;
      scope.querySelectorAll<HTMLDetailsElement>("details[open]").forEach((other) => {
        if (other !== details && (other.parentElement?.closest("details") ?? null) === level) other.open = false;
      });
    };
    document.addEventListener("click", onClick);
    return () => document.removeEventListener("click", onClick);
  }, []);
  return null;
}
