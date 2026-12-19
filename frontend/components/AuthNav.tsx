"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { ApiError, AUTH_CHANGED, announceAuthChange, auth, type User } from "@/lib/auth";

export default function AuthNav() {
  const [user, setUser] = useState<User | null | undefined>(undefined);
  const pathname = usePathname();
  const router = useRouter();

  useEffect(() => {
    // Only a real "not logged in" answer shows Log in; a network hiccup is tried again, so a
    // logged-in student is never shown as logged out just because the site was slow for a moment.
    let retry: ReturnType<typeof setTimeout> | undefined;
    const load = (tries = 0) => auth.me().then(setUser).catch((err) => {
      if (err instanceof ApiError && err.status === 401) setUser(null);
      else if (tries < 3) retry = setTimeout(() => load(tries + 1), 1500 * (tries + 1));
      else setUser(null);
    });
    const onChange = () => load();
    load();
    window.addEventListener(AUTH_CHANGED, onChange);
    return () => { clearTimeout(retry); window.removeEventListener(AUTH_CHANGED, onChange); };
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
      {user.role === "admin" && <Link href="/admin">Admin</Link>}
      <Link href="/student">My dashboard</Link>
      <Link href="/student/profile" className="muted">Hi, {user.name.split(" ")[0]}</Link>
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
