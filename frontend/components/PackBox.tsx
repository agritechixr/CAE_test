"use client";

/** One box per exam with the pack price and an Unlock button, so the price is not repeated on every test. */
import Link from "next/link";
import { useEffect, useState } from "react";
import Icon from "@/components/Icon";
import { AUTH_CHANGED } from "@/lib/auth";
import { dateIN, rupees, series as api, type SeriesCard } from "@/lib/series";

let cache: Promise<SeriesCard[]> | null = null;
const packs = () => (cache ??= api.list().catch(() => []));

export default function PackBox({ slug, counts }: { slug: string; counts: string }) {
  const [pack, setPack] = useState<SeriesCard | null>(null);
  useEffect(() => {
    let live = true;
    const load = () => packs().then((list) => live && setPack(list.find((p) => p.slug === slug) ?? null));
    const reset = () => { cache = null; load(); };
    load();
    window.addEventListener(AUTH_CHANGED, reset);
    return () => { live = false; window.removeEventListener(AUTH_CHANGED, reset); };
  }, [slug]);
  if (!pack || pack.is_free) return null;

  const href = `/series/${pack.slug}`;
  const year = Math.round(pack.validity_days / 30.4) >= 12 ? "1 year" : `${pack.validity_days} days`;
  if (pack.admin_view && !pack.access?.active) {
    return <div className="pack-box owned"><Icon name="check" size={18} /> <span><b>Admin view:</b> every test is open to you.</span></div>;
  }
  if (pack.access?.active) {
    return (
      <div className="pack-box owned">
        <Icon name="check" size={18} />
        <span><b>{pack.title}</b> unlocked · valid until {dateIN(pack.access.valid_until)}</span>
        <Link className="button small secondary" href={href}>Extend</Link>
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
