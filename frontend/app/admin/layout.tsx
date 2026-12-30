"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect } from "react";
import { useRequireUser } from "@/lib/useUser";

const TABS = [
  { href: "/admin/stats", label: "📈 Statistics" },
  { href: "/admin/overview", label: "📊 Overview" },
  { href: "/admin/people", label: "👥 People" },
  { href: "/admin/leaderboard", label: "🏆 Leaderboard" },
  { href: "/admin", label: "Users" },
  { href: "/admin/questions", label: "Questions" },
  { href: "/admin/questions/check", label: "✓ Check questions" },
  { href: "/admin/reports", label: "Reports" },
  { href: "/admin/messages", label: "Messages" },
  { href: "/admin/reviews", label: "Reviews" },
  { href: "/admin/daily-post", label: "Daily post" },
  { href: "/admin/notices", label: "📢 Notifications" },
  { href: "/admin/current-affairs", label: "📰 Current affairs" },
  { href: "/admin/research", label: "🔬 Research papers" },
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

  // The most specific tab wins (Check questions inside Questions).
  const current = TABS.filter((t) => (t.href === "/admin" ? pathname === "/admin" : pathname.startsWith(t.href)))
    .sort((a, b) => b.href.length - a.href.length)[0]?.href;
  const active = (href: string) => href === current;
  return (
    <>
      <nav className="tabs" aria-label="Admin sections">
        {TABS.map((t) => (
          <Link key={t.href} href={t.href} className={active(t.href) ? "active" : undefined}>{t.label}</Link>
        ))}
      </nav>
      {children}
    </>
  );
}
