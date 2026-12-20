"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

/** Slim launch-offer strip above the top bar, while places are left. Not on test, admin or checkout pages. */
export default function OfferStrip({ price, left, total }: { price: string; left: number; total: number }) {
  const pathname = usePathname();
  if (/^\/(admin|student\/test|series\/)/.test(pathname)) return null;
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
