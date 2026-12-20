import Link from "next/link";
import Icon from "@/components/Icon";
import type { LaunchOffer, PublicPack } from "@/lib/api";

const rupees = (p: number) => `₹${(p / 100).toLocaleString("en-IN", { maximumFractionDigits: 0 })}`;

/** Home page: the all-in-one exam pack, with the launch offer while places are left. */
export default function OfferBanner({ offer, packs }: { offer: LaunchOffer | null; packs: PublicPack[] }) {
  const paid = packs.filter((p) => !p.is_free && p.price_paise > 0);
  if (!paid.length) return null;
  const list = Math.min(...paid.map((p) => p.price_paise));
  const withOffer = paid.filter((p) => p.offer_price_paise != null);
  const best = withOffer.length ? Math.min(...withOffer.map((p) => p.offer_price_paise!)) : null;
  const used = offer?.total != null && offer.left != null ? offer.total - offer.left : null;
  const pct = offer?.total ? Math.max(4, Math.round(((used ?? 0) / offer.total) * 100)) : 0;
  const n = (x: number | undefined, one: string, many: string) => `${x ?? 0} ${(x ?? 0) === 1 ? one : many}`;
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
      <ul className="offer-packs" aria-label="Packs by exam">
        {paid.map((p) => (
          <li key={p.slug}>
            <Link href={`/series/${p.slug}`}>
              <b>{p.exam_name}</b>
              <span className="muted small">
                {n(p.contents?.previous_year, "PYQ paper", "PYQ papers")} · {n(p.contents?.full_length, "full mock", "full mocks")} · {n(p.contents?.chapter, "chapter test", "chapter tests")}
              </span>
              <span className="offer-pack-price">
                {p.offer_price_paise != null ? <><s>{rupees(p.price_paise)}</s> {rupees(p.offer_price_paise)}</> : rupees(p.price_paise)}
              </span>
            </Link>
          </li>
        ))}
      </ul>
    </section>
  );
}
