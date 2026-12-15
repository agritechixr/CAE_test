"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { AUTH_CHANGED, announceAuthChange, auth, type User } from "@/lib/auth";

export default function AuthNav() {
  const [user, setUser] = useState<User | null | undefined>(undefined);
  const pathname = usePathname();
  const router = useRouter();

  useEffect(() => {
    const load = () => auth.me().then(setUser).catch(() => setUser(null));
    load();
    window.addEventListener(AUTH_CHANGED, load);
    return () => window.removeEventListener(AUTH_CHANGED, load);
  }, [pathname]);

  if (user === undefined) return null;
  if (user === null) {
    return (
      <>
        <Link href="/login">Log in</Link>
        <Link href="/signup" className="button small">Sign up</Link>
      </>
    );
  }
  return (
    <>
      <span className="muted">Hi, {user.name.split(" ")[0]}</span>
      <button
        className="link"
        onClick={async () => {
          await auth.logout();
          announceAuthChange();
          router.push("/");
        }}
      >
        Log out
      </button>
    </>
  );
}
