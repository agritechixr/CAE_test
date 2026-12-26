"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

/** Slim offer strip above the top bar, while places are left: free for the first students, else the launch offer.
 * Not on test, admin or checkout pages. */
export default function OfferStrip({ price, left, total, free }: {
  price: string; left: number; total: number; free?: boolean;
}) {
  const pathname = usePathname();
  if (/^\/(admin|student\/test|series\/)/.test(pathname)) return null;
  if (free && pathname === "/") return null; // the home page has its own, bigger strip
  if (free) return (
    <div className="offer-strip">
      <span className="offer-strip-dot" aria-hidden="true" />
      <span>
        <b>Free for the first {total} students</b><span className="offer-strip-long">: every test, 12 months</span> · <b>{left} of {total}</b> places left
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
