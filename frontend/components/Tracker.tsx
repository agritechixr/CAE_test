"use client";

import { usePathname } from "next/navigation";
import { useEffect } from "react";

/** Counts page views for the owner's statistics: a random id kept in this browser, the page, and the
 *  site the visitor came from. No cookies, no third parties; skipped for Do Not Track and admin pages. */
export default function Tracker() {
  const path = usePathname();
  useEffect(() => {
    if (!path || path.startsWith("/admin") || navigator.doNotTrack === "1") return;
    let id: string | null = null;
    try {
      id = localStorage.getItem("ae_vid");
      if (!id) {
        id = crypto.randomUUID?.() ?? `${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 12)}`;
        localStorage.setItem("ae_vid", id);
      }
    } catch {
      return; // storage blocked: do not count
    }
    const first = !sessionStorage.getItem("ae_seen");
    sessionStorage.setItem("ae_seen", "1");
    const params = new URLSearchParams(window.location.search);
    fetch("/api/v1/track", {
      method: "POST", keepalive: true, credentials: "same-origin",
      headers: { "content-type": "application/json" },
      body: JSON.stringify({
        visitor_id: id, path,
        referrer: first ? document.referrer || null : null,
        // "telegram:promo": the source and which post (campaign) the visitor came from
        utm_source: params.get("utm_source")
          ? [params.get("utm_source"), params.get("utm_campaign")].filter(Boolean).join(":") : null,
      }),
    }).catch(() => {});
  }, [path]);
  return null;
}
