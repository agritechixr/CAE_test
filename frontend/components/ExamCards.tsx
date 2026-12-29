"use client";

/**
 * Exams as cards (drawing, name, what is inside, and the pack price unless `showPrice` is off). Each card opens
 * that exam's own page (`${base}/${code}`, e.g. /mock-tests/GATE_AG). A logged-in student's own exams come first.
 * `openAll` (while searching the syllabus) shows every matching exam's `body`, one under the other, instead.
 * Used by Mock tests, Previous papers and Syllabus.
 */
import Link from "next/link";
import { type ReactNode, useEffect, useState } from "react";
import ExamArt from "@/components/ExamArt";
import Icon from "@/components/Icon";
import { useFreeOffer } from "@/lib/freeoffer";
import { useMine } from "@/lib/mine";
import { packList, rupees, type SeriesCard } from "@/lib/series";

export type ExamCardItem = {
  code: string;
  category: string;
  short: string;
  name: string;
  /** What is inside, as chips: [number or text, label], e.g. [32, "PYQ"]; zero counts are left out. */
  chips: [number | string, string][];
  /** Nothing here yet for this exam: shown as "Coming soon" and listed after the others. */
  empty?: boolean;
  packSlug?: string | null;
  /** Shown only while searching (`openAll`). */
  body?: ReactNode;
};

function Price({ pack }: { pack: SeriesCard | undefined }) {
  const free = useFreeOffer();
  if (!pack) return null;
  if (pack.access?.active) return <span className="xc-price owned"><Icon name="check" size={14} /> Unlocked</span>;
  if (pack.is_free || free) return <span className="xc-price">Free</span>;
  return (
    <span className="xc-price">
      {pack.offer_price_paise != null && <s>{rupees(pack.price_paise)}</s>}
      <b>{rupees(pack.offer_price_paise ?? pack.price_paise)}</b>
    </span>
  );
}

type Props = { items: ExamCardItem[]; base: string; openAll?: boolean; action?: string; showPrice?: boolean };

export default function ExamCards({ items, base, openAll = false, action = "View tests", showPrice = true }: Props) {
  const mine = useMine();
  const [packs, setPacks] = useState<SeriesCard[]>([]);
  useEffect(() => { if (showPrice) packList().then(setPacks); }, [mine?.loggedIn, showPrice]);

  if (openAll) {
    return (
      <>
        {items.map((i) => (
          <div key={i.code} id={i.code} className="xc-panel">
            <div className="xc-panel-head">
              <h3>{i.short} <span className="muted small">{i.name}</span></h3>
              <Link className="button small secondary" href={`${base}/${i.code}`}>Open →</Link>
            </div>
            {i.body}
          </div>
        ))}
      </>
    );
  }

  const own = new Set(mine?.exams ?? []);
  const lastIfEmpty = (a: ExamCardItem, b: ExamCardItem) => Number(Boolean(a.empty)) - Number(Boolean(b.empty));
  const groups: [string, ExamCardItem[]][] = [];
  const yours = items.filter((i) => own.has(i.code)).sort(lastIfEmpty);
  if (yours.length) groups.push(["Your exams", yours]);
  for (const i of items.filter((x) => !own.has(x.code))) {
    const title = yours.length ? `Other exams · ${i.category}` : i.category;
    const g = groups.find(([t]) => t === title);
    if (g) g[1].push(i); else groups.push([title, [i]]);
  }
  for (const [, list] of groups) list.sort(lastIfEmpty);

  return (
    <>
      {groups.map(([title, list]) => (
        <section key={title} className="list-group">
          <h2 className="list-group-title">{title}</h2>
          <div className="xc-grid">
            {list.map((i) => {
              const chips = i.chips.filter(([n]) => n !== 0 && n !== "");
              return (
                <Link key={i.code} id={i.code} href={`${base}/${i.code}`} className={`xc-card${i.empty ? " is-empty" : ""}`}>
                  <span className="xc-art"><ExamArt code={i.code} label="" /><b>{i.short}</b></span>
                  <span className="xc-body">
                    <span className="xc-name">{i.name}</span>
                    {i.empty ? <span className="xc-counts muted">Coming soon</span> : (
                      <span className="xc-counts">
                        {chips.map(([n, label], k) => <span key={k}><b>{n}</b>{label && ` ${label}`}</span>)}
                      </span>
                    )}
                    <span className="xc-foot">
                      {showPrice ? <Price pack={packs.find((p) => p.slug === i.packSlug)
                        ?? packs.find((p) => p.exam_code === i.code && !p.is_free && p.price_paise > 0)} /> : <span />}
                      <span className="xc-open">{action} →</span>
                    </span>
                  </span>
                </Link>
              );
            })}
          </div>
        </section>
      ))}
    </>
  );
}
