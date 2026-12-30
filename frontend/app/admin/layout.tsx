"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect } from "react";
import { useRequireUser } from "@/lib/useUser";

type Tab = { href: string; label: string; views?: { href: string; label: string }[] };

/** `views`: pages that share one menu entry; they show as a second row of buttons when it is open. */
const TABS: Tab[] = [
  { href: "/admin/stats", label: "Statistics", views: [
    { href: "/admin/stats", label: "Visitors" }, { href: "/admin/overview", label: "Overview" }] },
  { href: "/admin/people", label: "Students", views: [
    { href: "/admin/people", label: "Progress" }, { href: "/admin", label: "Accounts" }] },
  { href: "/admin/leaderboard", label: "Leaderboard" },
  { href: "/admin/questions", label: "Questions" },
  { href: "/admin/questions/check", label: "Check questions" },
  { href: "/admin/reports", label: "Reports" },
  { href: "/admin/messages", label: "Messages" },
  { href: "/admin/reviews", label: "Reviews" },
  { href: "/admin/daily-post", label: "Daily post" },
  { href: "/admin/notices", label: "Notifications" },
  { href: "/admin/current-affairs", label: "Current affairs" },
  { href: "/admin/research", label: "Research papers" },
  { href: "/admin/tests", label: "Tests" },
  { href: "/admin/series", label: "Test series" },
  { href: "/admin/sales", label: "Sales" },
  { href: "/admin/import", label: "Import" },
  { href: "/admin/documents", label: "Documents" },
  { href: "/admin/catalog", label: "Catalogue" },
];

/** Every /admin page: admins only (the API checks this too), with the section tabs. */
export default function AdminLayout({ children }: { children: React.ReactNode }) {
  const { user } = useRequireUser();
  const router = useRouter();
  const pathname = usePathname();

  useEffect(() => {
    if (user && user.role !== "admin") router.replace("/student");
  }, [user, router]);

  if (!user || user.role !== "admin") return <p className="muted">Loading…</p>;

  // The most specific page wins (Check questions inside Questions).
  const at = TABS.flatMap((t) => (t.views ?? [t]).map((v) => ({ tab: t, href: v.href })))
    .filter((p) => (p.href === "/admin" ? pathname === "/admin" : pathname.startsWith(p.href)))
    .sort((a, b) => b.href.length - a.href.length)[0];
  const row = (links: { href: string; label: string }[], open?: string) => links.map((l) => (
    <Link key={l.href} href={l.href} className={l.href === open ? "active" : undefined}
          aria-current={l.href === open ? "page" : undefined}>{l.label}</Link>
  ));
  return (
    <>
      <nav className="tabs" aria-label="Admin sections">
        {row(TABS, at?.tab.href)}
      </nav>
      {at?.tab.views && <nav className="tabs sub" aria-label={`${at.tab.label} pages`}>{row(at.tab.views, at.href)}</nav>}
      {children}
    </>
  );
}
