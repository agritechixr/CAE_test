"use client";

import { useEffect, useState } from "react";
import { AUTH_CHANGED, auth } from "@/lib/auth";

/** Shows its content only to a signed-in admin: notes for the site's owner, not for students. */
export default function AdminOnly({ children }: { children: React.ReactNode }) {
  const [admin, setAdmin] = useState(false);

  useEffect(() => {
    const load = () => auth.me().then((u) => setAdmin(u?.role === "admin")).catch(() => setAdmin(false));
    load();
    window.addEventListener(AUTH_CHANGED, load);
    return () => window.removeEventListener(AUTH_CHANGED, load);
  }, []);

  return admin ? <>{children}</> : null;
}
