import Link from "next/link";
import Icon from "@/components/Icon";
import TileArt, { type ArtName } from "@/components/TileArt";

type IconName = Parameters<typeof Icon>[0]["name"];

/** "All exams › GATE AG › Syllabus › Farm Power": every step but the last is a link. */
export function Crumbs({ items }: { items: { label: string; href?: string }[] }) {
  return (
    <nav className="crumbs" aria-label="Breadcrumb">
      {items.map((c, i) => (
        <span key={i}>
          {i > 0 && <span className="crumb-sep" aria-hidden>›</span>}
          {c.href ? <Link href={c.href}>{c.label}</Link> : <span aria-current="page">{c.label}</span>}
        </span>
      ))}
    </nav>
  );
}

export type TileItem = {
  href: string; title: string; meta?: string; note?: string; badge?: string;
  icon?: IconName; mark?: string; // a short mark (number or letters) when there is no icon
  art?: ArtName; // a drawing across the top of the tile, in place of the mark
};

const TONES = 6;

/** Square tiles that each open their own page. */
export function Tiles({ items, big = false }: { items: TileItem[]; big?: boolean }) {
  return (
    <div className={`tiles${big ? " big" : ""}`}>
      {items.map((t, i) => (
        <Link key={t.href} href={t.href} className={`tile tone-${i % TONES}${t.art ? " has-art" : ""}`}>
          {t.art ? <TileArt name={t.art} />
            : <span className="tile-mark" aria-hidden>{t.icon ? <Icon name={t.icon} size={big ? 26 : 22} /> : t.mark}</span>}
          <span className="tile-title">{t.title}</span>
          {t.note && <span className="tile-note">{t.note}</span>}
          <span className="tile-foot">
            <span className="tile-meta">{t.meta}{t.badge && <span className="chip free">{t.badge}</span>}</span>
            <span className="tile-go" aria-hidden>→</span>
          </span>
        </Link>
      ))}
    </div>
  );
}

/** Previous and next pages at the same level, so students can walk through without going back up. */
export function PrevNext({ prev, next }: { prev?: { href: string; label: string }; next?: { href: string; label: string } }) {
  if (!prev && !next) return null;
  return (
    <nav className="prev-next" aria-label="Previous and next">
      {prev ? <Link href={prev.href} className="pn prev"><small>← Previous</small><b>{prev.label}</b></Link> : <span />}
      {next ? <Link href={next.href} className="pn next"><small>Next →</small><b>{next.label}</b></Link> : <span />}
    </nav>
  );
}

/** A name for addresses: "Soil and Water Conservation Engineering" → "soil-and-water-conservation-engineering". */
export const slugify = (s: string) =>
  s.toLowerCase().normalize("NFKD").replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "").slice(0, 80) || "x";

/** "Soil and Water Conservation" → "SW": a mark for a tile. */
export const initials = (s: string) =>
  s.split(/[\s,&()/-]+/).filter((w) => w && !/^(and|of|the|in|for)$/i.test(w)).slice(0, 2).map((w) => w[0].toUpperCase()).join("");
