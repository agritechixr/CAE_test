"use client";

/**
 * Exams as cards (drawing, name, what is inside, and the pack price unless `showPrice` is off). Clicking a card opens
 * that exam's `body` in a panel under its group; clicking it again closes it. A logged-in student's own exams come
 * first, with their main exam open; `open` (from ?exam=) opens that exam instead. `openAll` (while searching) shows
 * every exam's panel, one under the other, without the cards. Used by Mock tests, Previous papers and Syllabus.
 */
import { useRouter } from "next/navigation";
import { type ReactNode, useEffect, useRef, useState, useTransition } from "react";
import ExamArt from "@/components/ExamArt";
import Icon from "@/components/Icon";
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
  /** The exam's panel. null: not sent with the page (to keep it small); opening the card asks the server for
   * the page again with ?exam= set, and the panel arrives with it. */
  body: ReactNode | null;
};

const isEmpty = (i: ExamCardItem) => Boolean(i.empty);

function Price({ pack }: { pack: SeriesCard | undefined }) {
  if (!pack) return null;
  if (pack.access?.active) return <span className="xc-price owned"><Icon name="check" size={14} /> Unlocked</span>;
  if (pack.is_free) return <span className="xc-price">Free</span>;
  return (
    <span className="xc-price">
      {pack.offer_price_paise != null && <s>{rupees(pack.price_paise)}</s>}
      <b>{rupees(pack.offer_price_paise ?? pack.price_paise)}</b>
    </span>
  );
}

type Props = { items: ExamCardItem[]; open: string | null; openAll?: boolean; action?: string; showPrice?: boolean };

export default function ExamCards({ items, open, openAll = false, action = "View tests", showPrice = true }: Props) {
  const mine = useMine();
  const [packs, setPacks] = useState<SeriesCard[]>([]);
  const [chosen, setChosen] = useState<string | null | undefined>(undefined); // undefined: not decided yet
  const panel = useRef<HTMLDivElement>(null);
  const router = useRouter();
  const [loading, startLoading] = useTransition();

  useEffect(() => { if (showPrice) packList().then(setPacks); }, [mine?.loggedIn, showPrice]);

  const own = new Set(mine?.exams ?? []);
  const auto = open ?? (mine?.primary && own.has(mine.primary) ? mine.primary : [...own][0] ?? null);
  const current = chosen === undefined ? auto : chosen;

  function pick(code: string) {
    const next = current === code ? null : code;
    setChosen(next);
    const url = new URL(window.location.href);
    if (next) url.searchParams.set("exam", next); else url.searchParams.delete("exam");
    if (next && items.find((i) => i.code === next)?.body === null) {
      startLoading(() => router.replace(`${url.pathname}${url.search}`, { scroll: false }));
    } else {
      window.history.replaceState(null, "", url);
    }
    if (next) requestAnimationFrame(() => panel.current?.scrollIntoView({ behavior: "smooth", block: "start" }));
  }

  // The student's own exam opens by itself: fetch its panel if the page came without it.
  useEffect(() => {
    if (chosen === undefined && auto && !open && items.find((i) => i.code === auto)?.body === null) {
      startLoading(() => router.replace(`${window.location.pathname}?exam=${auto}`, { scroll: false }));
    }
  }, [auto, chosen, open, items, router]);

  const lastIfEmpty = (a: ExamCardItem, b: ExamCardItem) => Number(isEmpty(a)) - Number(isEmpty(b));
  const groups: [string, ExamCardItem[]][] = [];
  const yours = items.filter((i) => own.has(i.code)).sort(lastIfEmpty);
  if (yours.length) groups.push(["Your exams", yours]);
  for (const i of items.filter((x) => !own.has(x.code))) {
    const title = yours.length ? `Other exams · ${i.category}` : i.category;
    const g = groups.find(([t]) => t === title);
    if (g) g[1].push(i); else groups.push([title, [i]]);
  }
  for (const [, list] of groups) list.sort(lastIfEmpty);

  if (openAll) {
    return (
      <>
        {items.map((i) => (
          <div key={i.code} id={i.code} className="xc-panel">
            <div className="xc-panel-head"><h3>{i.short} <span className="muted small">{i.name}</span></h3></div>
            {i.body}
          </div>
        ))}
      </>
    );
  }

  return (
    <>
      {groups.map(([title, list]) => {
        const sel = list.find((i) => i.code === current);
        return (
          <section key={title} className="list-group">
            <h2 className="list-group-title">{title}</h2>
            <div className="xc-grid">
              {list.map((i) => {
                const empty = isEmpty(i);
                const chips = i.chips.filter(([n]) => n !== 0 && n !== "");
                const isOpen = current === i.code;
                return (
                  <button key={i.code} type="button" id={i.code}
                          className={`xc-card${isOpen ? " open" : ""}${empty ? " is-empty" : ""}`}
                          aria-expanded={isOpen} aria-controls={`panel-${i.code}`} onClick={() => pick(i.code)}>
                    <span className="xc-art"><ExamArt code={i.code} label="" /><b>{i.short}</b></span>
                    <span className="xc-body">
                      <span className="xc-name">{i.name}</span>
                      {empty ? <span className="xc-counts muted">Coming soon</span> : (
                        <span className="xc-counts">
                          {chips.map(([n, label], k) => <span key={k}><b>{n}</b>{label && ` ${label}`}</span>)}
                        </span>
                      )}
                      <span className="xc-foot">
                        {showPrice ? <Price pack={packs.find((p) => p.slug === i.packSlug)
                          ?? packs.find((p) => p.exam_code === i.code && !p.is_free && p.price_paise > 0)} /> : <span />}
                        <span className="xc-open">{isOpen ? (loading && i.body === null ? "Loading…" : "Close ▴") : `${action} ▾`}</span>
                      </span>
                    </span>
                  </button>
                );
              })}
            </div>
            {sel && (
              <div ref={panel} id={`panel-${sel.code}`} className="xc-panel" role="region" aria-label={`${sel.short} tests`}>
                <div className="xc-panel-head">
                  <h3>{sel.short} <span className="muted small">{sel.name}</span></h3>
                  <button type="button" className="button small secondary" onClick={() => pick(sel.code)}>Close</button>
                </div>
                {sel.body ?? <p className="muted xc-loading">Loading tests…</p>}
              </div>
            )}
          </section>
        );
      })}
    </>
  );
}
