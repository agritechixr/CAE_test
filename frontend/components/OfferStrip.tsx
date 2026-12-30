"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useState } from "react";
import { AUTH_CHANGED, auth } from "@/lib/auth";

/** Slim offer strip above the top bar, while places are left: free for the first students, else the launch offer.
 * Not on test, admin or checkout pages, and the free places not for a student who is logged in. */
export default function OfferStrip({ price, left, total, free, signedIn }: {
  price: string; left: number; total: number; free?: boolean; signedIn: boolean;
}) {
  const pathname = usePathname();
  const [inside, setInside] = useState(signedIn);
  useEffect(() => { // logging in or out without a page reload
    const check = () => { auth.me().then((u) => setInside(Boolean(u))).catch(() => setInside(false)); };
    window.addEventListener(AUTH_CHANGED, check);
    return () => window.removeEventListener(AUTH_CHANGED, check);
  }, []);
  if (/^\/(admin|student\/test|series\/)/.test(pathname)) return null;
  if (free && inside) return null;
  if (free && pathname === "/") return null; // the home page has its own, bigger strip
  if (free) return (
    <div className="offer-strip">
      <span className="offer-strip-dot" aria-hidden="true" />
      <span>
        <b>Free for the first {total} students</b><span className="offer-strip-long">: every test of every exam</span> · <b>{left} of {total}</b> places left
      </span>
      <Link href="/signup">Sign up free →</Link>
    </div>
  );
  return (
    <div className="offer-strip">
      <span className="offer-strip-dot" aria-hidden="true" />
      <span>
        <b>Launch offer:</b> {price}<span className="offer-strip-long"> per exam for 1 year</span> · <b>{left} of {total}</b> places left
      </span>
      <Link href="/series">Get it →</Link>
    </div>
  );
}
