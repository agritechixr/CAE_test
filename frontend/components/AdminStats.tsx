"use client";

import { useEffect, useState } from "react";
import { AUTH_CHANGED, auth } from "@/lib/auth";

type Stat = { value: number; label: string };

/** Content counts on the home page: shown to admins only (students do not need them). */
export default function AdminStats({ stats }: { stats: Stat[] }) {
  const [admin, setAdmin] = useState(false);

  useEffect(() => {
    const load = () => auth.me().then((u) => setAdmin(u?.role === "admin")).catch(() => setAdmin(false));
    load();
    window.addEventListener(AUTH_CHANGED, load);
    return () => window.removeEventListener(AUTH_CHANGED, load);
  }, []);

  if (!admin) return null;
  return (
    <div className="hero-stats" aria-label="Content on the site (admin only)">
      {stats.map((s) => (
        <div key={s.label}><b>{s.value.toLocaleString("en-IN")}</b><span>{s.label}</span></div>
      ))}
      <p className="hint hero-stats-note">Visible to admins only.</p>
    </div>
  );
}
