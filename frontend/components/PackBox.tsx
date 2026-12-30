"use client";

/** One box per exam with the pack price and an Unlock button, so the price is not repeated on every test. */
import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useState } from "react";
import Icon from "@/components/Icon";
import { AUTH_CHANGED } from "@/lib/auth";
import { freeHref, useFreeOffer } from "@/lib/freeoffer";
import { useMine } from "@/lib/mine";
import { dateIN, daysLeft, noEndShown, packList, rupees, type SeriesCard } from "@/lib/series";

export default function PackBox({ slug, counts }: { slug: string; counts: string }) {
  const free = useFreeOffer();
  const mine = useMine();
  const pathname = usePathname();
  const [pack, setPack] = useState<SeriesCard | null>(null);
  useEffect(() => {
    let live = true;
    const load = (fresh = false) => packList(fresh).then((list) => live && setPack(list.find((p) => p.slug === slug) ?? null));
    const reset = () => load(true);
    load();
    window.addEventListener(AUTH_CHANGED, reset);
    return () => { live = false; window.removeEventListener(AUTH_CHANGED, reset); };
  }, [slug]);
  if (!pack || pack.is_free) return null;

  const href = `/series/${pack.slug}`;
  const year = Math.round(pack.validity_days / 30.4) >= 12 ? "1 year" : `${pack.validity_days} days`;
  if (pack.admin_view && !pack.access?.active) {
    return <div className="pack-box owned"><Icon name="check" size={18} /> <span><b>Admin / tester:</b> every test is open to you.</span></div>;
  }
  if (pack.access?.active) {
    return (
      <div className="pack-box owned">
        <Icon name="check" size={18} />
        <span><b>{pack.title}</b> {noEndShown(pack.access) ? "is open to you, free" : `unlocked · valid until ${dateIN(pack.access.valid_until)}`}</span>
        <Link className="button small secondary" href={href}>{daysLeft(pack.access.valid_until) > 30 ? "Open" : "Extend"}</Link>
      </div>
    );
  }
  if (free) {
    return (
      <div className="pack-box">
        <div className="pack-box-info">
          <b><Icon name="gift" size={16} /> Free: {mine?.loggedIn ? "open" : "sign up to open"} every {pack.exam_name} test</b>
          <span className="muted small">{counts ? `${counts} · ` : ""}solutions and ranks · no payment</span>
        </div>
        <div className="pack-box-buy">
          <span className="small"><b>{free.left}</b> of {free.total} free places left</span>
          <Link className="button" href={freeHref(mine?.loggedIn, pack.slug, pathname)}>{mine?.loggedIn ? "Open all free" : "Sign up free"}</Link>
        </div>
      </div>
    );
  }
  const offer = pack.offer_price_paise;
  return (
    <div className="pack-box">
      <div className="pack-box-info">
        <b><Icon name="lock" size={16} /> Unlock every test with the {pack.title}</b>
        <span className="muted small">{counts ? `${counts} · ` : ""}solutions and ranks · {year} access, new tests included</span>
      </div>
      <div className="pack-box-buy">
        <span className="pack-box-price">
          {offer != null ? <><s className="muted">{rupees(pack.price_paise)}</s> <b>{rupees(offer)}</b>
            <span className="chip free">Launch offer</span></> : <b>{rupees(pack.price_paise)}</b>}
        </span>
        <Link className="button" href={href}>Unlock all</Link>
      </div>
    </div>
  );
}
