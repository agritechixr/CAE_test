import Link from "next/link";
import Icon from "@/components/Icon";
import type { EarlyOffer, LaunchOffer, PublicPack } from "@/lib/api";

export const rupees = (p: number) => `₹${(p / 100).toLocaleString("en-IN", { maximumFractionDigits: 0 })}`;

/** Home page: the all-in-one exam pack. While places are left, it is free for the first students (every pack
 * opens at sign-up); after that, the launch offer while it has uses left. Each exam's own price and contents are on
 * its card under "Choose your exam". */
export default function OfferBanner({ offer, packs, early }: {
  offer: LaunchOffer | null; packs: PublicPack[]; early?: EarlyOffer | null;
}) {
  const paid = packs.filter((p) => !p.is_free && p.price_paise > 0);
  if (!paid.length) return null;
  if (early && early.left > 0) return <EarlyBanner early={early} list={Math.min(...paid.map((p) => p.price_paise))} />;
  const list = Math.min(...paid.map((p) => p.price_paise));
  const withOffer = paid.filter((p) => p.offer_price_paise != null);
  const best = withOffer.length ? Math.min(...withOffer.map((p) => p.offer_price_paise!)) : null;
  const used = offer?.total != null && offer.left != null ? offer.total - offer.left : null;
  const pct = offer?.total ? Math.max(4, Math.round(((used ?? 0) / offer.total) * 100)) : 0;
  // A flat launch discount is shown as the percentage it makes of the price (₹1,000 off ₹1,999 = 50%).
  const percent = offer?.percent ?? (offer?.discount_paise ? Math.round((offer.discount_paise / list) * 100) : null);
  const POINTS = [
    <>All <b>previous-year papers (PYQ)</b> as timed tests with solutions</>,
    <><b>Full-length mock tests</b> in the real exam pattern</>,
    <><b>Chapter-wise tests</b> for every subject of your syllabus</>,
    <>Result analysis, ranks, and every new test added during the year</>,
  ];
  return (
    <section className="offer-banner" aria-labelledby="offer-title">
      <div className="offer-text">
        {offer && best !== null ? (
          <span className="offer-flag"><Icon name="tag" size={15} /> Launch offer{offer.total ? ` · first ${offer.total} students` : ""}</span>
        ) : (
          <span className="offer-flag calm"><Icon name="layers" size={15} /> One pack per exam</span>
        )}
        <h2 id="offer-title">Everything for your exam, for one full year</h2>
        <ul className="offer-points">
          {POINTS.map((text, i) => <li key={i}><Icon name="check" size={18} />{" "}<span>{text}</span></li>)}
        </ul>
      </div>
      <div className="offer-price-panel">
        <span className="offer-price-label">{best !== null ? "Launch price, per exam" : "Price per exam"}</span>
        <div className="offer-price-row">
          <span className="offer-price">{rupees(best ?? list)}</span>
          {best !== null && <s>{rupees(list)}</s>}
          {best !== null && percent ? <span className="offer-save">{percent}% off</span> : null}
        </div>
        <span className="muted small">12 months access · all tests of your exam</span>
        {offer && best !== null && offer.left != null && offer.total != null && (
          <div className="offer-meter">
            <div className="offer-meter-bar"><div style={{ width: `${pct}%` }} /></div>
            <span className="small"><b>{offer.left}</b> of {offer.total} places left · applied automatically
              (code <b>{offer.code}</b>)</span>
          </div>
        )}
        <Link className="button offer-cta" href="/series">{best !== null ? "Get the launch price" : "See the packs"}{" "}
          <Icon name="arrowRight" size={18} /></Link>
        <Link className="offer-free" href="/demo">or try a free test first</Link>
      </div>
    </section>
  );
}

const EARLY_POINTS = [
  <>Every exam pack: <b>GATE AG, ICAR T-3/T-4, BPSC AE</b> and the rest</>,
  <>All <b>previous-year papers</b>, <b>full-length mocks</b> and <b>chapter-wise tests</b></>,
  <>Score, solutions and your all-India rank</>,
  <>No payment, no coupon: it opens as soon as you sign up</>,
];

function EarlyBanner({ early, list }: { early: EarlyOffer; list: number }) {
  const used = early.total - early.left;
  const pct = Math.max(4, Math.round((used / early.total) * 100));
  return (
    <section className="offer-banner" aria-labelledby="offer-title">
      <div className="offer-text">
        <span className="offer-flag"><Icon name="tag" size={15} /> Free for the first {early.total} students</span>
        <h2 id="offer-title">Every test free for one full year</h2>
        <ul className="offer-points">
          {EARLY_POINTS.map((text, i) => <li key={i}><Icon name="check" size={18} />{" "}<span>{text}</span></li>)}
        </ul>
      </div>
      <div className="offer-price-panel">
        <span className="offer-price-label">For the first {early.total} students</span>
        <div className="offer-price-row">
          <span className="offer-price">₹0</span>
          <s>{rupees(list)}</s>
          <span className="offer-save">100% free</span>
        </div>
        <span className="muted small">12 months access · every exam pack</span>
        <div className="offer-meter">
          <div className="offer-meter-bar"><div style={{ width: `${pct}%` }} /></div>
          <span className="small"><b>{early.left}</b> of {early.total} places left</span>
        </div>
        <Link className="button offer-cta" href="/signup">Sign up free <Icon name="arrowRight" size={18} /></Link>
        <Link className="offer-free" href="/login">Already have an account? Log in</Link>
      </div>
    </section>
  );
}
