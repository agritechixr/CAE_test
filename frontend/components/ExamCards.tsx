"use client";

/**
 * Exams as square cards (drawing, name, what is inside, pack price). Clicking a card opens that exam's tests in a
 * panel under its group; clicking it again closes it. A logged-in student's own exams come first, with their main
 * exam open; `open` (from ?exam=) opens that exam instead.
 */
import { type ReactNode, useEffect, useRef, useState } from "react";
import ExamArt from "@/components/ExamArt";
import Icon from "@/components/Icon";
import { useMine } from "@/lib/mine";
import { packList, rupees, type SeriesCard } from "@/lib/series";

export type ExamCardItem = {
  code: string;
  category: string;
  short: string;
  name: string;
  counts: { pyq: number; full: number; chapter: number };
  packSlug: string | null;
  body: ReactNode;
};

const total = (i: ExamCardItem) => i.counts.pyq + i.counts.full + i.counts.chapter;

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

export default function ExamCards({ items, open }: { items: ExamCardItem[]; open: string | null }) {
  const mine = useMine();
  const [packs, setPacks] = useState<SeriesCard[]>([]);
  const [chosen, setChosen] = useState<string | null | undefined>(undefined); // undefined: not decided yet
  const panel = useRef<HTMLDivElement>(null);

  useEffect(() => { packList().then(setPacks); }, [mine?.loggedIn]);

  const own = new Set(mine?.exams ?? []);
  const auto = open ?? (mine?.primary && own.has(mine.primary) ? mine.primary : [...own][0] ?? null);
  const current = chosen === undefined ? auto : chosen;

  function pick(code: string) {
    const next = current === code ? null : code;
    setChosen(next);
    const url = new URL(window.location.href);
    if (next) url.searchParams.set("exam", next); else url.searchParams.delete("exam");
    window.history.replaceState(null, "", url);
    if (next) requestAnimationFrame(() => panel.current?.scrollIntoView({ behavior: "smooth", block: "start" }));
  }

  const lastIfEmpty = (a: ExamCardItem, b: ExamCardItem) => Number(total(a) === 0) - Number(total(b) === 0);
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
      {groups.map(([title, list]) => {
        const sel = list.find((i) => i.code === current);
        return (
          <section key={title} className="list-group">
            <h2 className="list-group-title">{title}</h2>
            <div className="xc-grid">
              {list.map((i) => {
                const empty = total(i) === 0;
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
                          {i.counts.pyq > 0 && <span><b>{i.counts.pyq}</b> PYQ</span>}
                          {i.counts.full > 0 && <span><b>{i.counts.full}</b> Full mocks</span>}
                          {i.counts.chapter > 0 && <span><b>{i.counts.chapter}</b> Chapter</span>}
                        </span>
                      )}
                      <span className="xc-foot">
                        <Price pack={packs.find((p) => p.slug === i.packSlug)} />
                        <span className="xc-open">{isOpen ? "Close ▴" : "View tests ▾"}</span>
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
                {sel.body}
              </div>
            )}
          </section>
        );
      })}
    </>
  );
}
