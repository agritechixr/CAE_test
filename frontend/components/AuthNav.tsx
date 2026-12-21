"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import Icon from "@/components/Icon";
import { ApiError, AUTH_CHANGED, announceAuthChange, auth, type User } from "@/lib/auth";

/** Log in / Sign up, or the account links. `side`: rows with icons for the left sidebar. */
export default function AuthNav({ side = false }: { side?: boolean }) {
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
  const here = (p: string) => (pathname === p || pathname.startsWith(p + "/") ? "page" as const : undefined);
  const logout = async () => {
    await auth.logout();
    announceAuthChange();
    router.push("/");
  };
  if (side) {
    return user === null ? (
      <>
        <Link href="/login" className="side-link" aria-current={here("/login")} title="Log in"><Icon name="login" size={18} /><span>Log in</span></Link>
        <Link href="/signup" className="button side-signup" title="Sign up (free)"><span>Sign up free</span><Icon name="arrowRight" size={16} /></Link>
      </>
    ) : (
      <>
        {user.role === "admin" && <Link href="/admin" className="side-link" aria-current={here("/admin")} title="Admin"><Icon name="building" size={18} /><span>Admin</span></Link>}
        <Link href="/student" className="side-link" aria-current={pathname === "/student" ? "page" : undefined} title="My dashboard"><Icon name="chart" size={18} /><span>My dashboard</span></Link>
        <Link href="/student/profile" className="side-link side-user" aria-current={here("/student/profile")} title="Profile">
          <span className="side-avatar">{user.name.trim().charAt(0).toUpperCase() || "?"}</span><span>{user.name.split(" ")[0]}</span></Link>
        <button type="button" className="side-link" onClick={logout} title="Log out"><Icon name="logout" size={18} /><span>Log out</span></button>
      </>
    );
  }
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
