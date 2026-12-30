"use client";

import Link from "next/link";
import ExamArt from "@/components/ExamArt";
import Icon from "@/components/Icon";
import { packChips } from "@/lib/packchips";
import { useEffect, useMemo, useState } from "react";
import { ApiError } from "@/lib/auth";
import { useFreeOffer } from "@/lib/freeoffer";
import { daysLeft, noEndShown, rupees, series as api, type SeriesCard } from "@/lib/series";

/** Public catalogue: every active test series, grouped by examination. */
export default function SeriesCatalogue() {
  const [items, setItems] = useState<SeriesCard[] | null>(null);
  const [exam, setExam] = useState("");
  const [error, setError] = useState<string | null>(null);
  const free = useFreeOffer();

  useEffect(() => {
    api.list().then(setItems).catch((err) => setError(err instanceof ApiError ? err.message : "Could not load the test series."));
  }, []);

  const exams = useMemo(() => {
    const seen = new Map<string, string>();
    (items ?? []).forEach((s) => seen.set(s.exam_code, s.exam_name));
    return [...seen.entries()];
  }, [items]);

  if (error) return <p className="error">{error}</p>;
  if (!items) return <p className="muted">Loading…</p>;
  const shown = items.filter((s) => !exam || s.exam_code === exam);

  return (
    <>
      <h1>Test series</h1>
      <p className="muted">One pack per exam{free ? "" : " for 1 year"}: every previous-year paper, full-length mock tests and chapter-wise
        tests, with new tests added every month. Each exam also has one free test per section.</p>
      {exams.length > 1 && (
        <div className="status-tabs" role="group" aria-label="Filter by examination">
          <button className={exam === "" ? "active" : undefined} onClick={() => setExam("")}>All</button>
          {exams.map(([code, name]) => (
            <button key={code} className={exam === code ? "active" : undefined} onClick={() => setExam(code)}>{name}</button>
          ))}
        </div>
      )}
      {shown.length === 0 ? (
        <div className="card"><p className="muted">No test series are on sale yet. Please check back soon.</p></div>
      ) : (
        <div className="xc-grid">{shown.map((s) => <SeriesTile key={s.slug} s={s} />)}</div>
      )}
    </>
  );
}

/** The same card as the home page and Mock tests: exam drawing, what is open today, price, and a link to the pack. */
function SeriesTile({ s }: { s: SeriesCard }) {
  const free = useFreeOffer();
  const { chips, coming } = packChips(s);
  const valid = s.validity_days >= 365 ? "1 year" : `${s.validity_days} days`;
  return (
    <Link href={`/series/${s.slug}`} className="xc-card">
      <span className="xc-art"><ExamArt code={s.exam_code} label="" /><b>{s.exam_name}</b></span>
      <span className="xc-body">
        <span className="xc-tag">{[!free && `Valid ${valid}`, s.free_tests > 0 && `${s.free_tests} free`].filter(Boolean).join(" · ")}</span>
        <span className="xc-name">{s.title}</span>
        <span className="xc-counts">
          {chips.map(([n, l]) => <span key={l}><b>{n}</b> {l}</span>)}
          {coming > 0 && <span className="xc-coming" title="Released week by week; included in the pack">+{coming} coming</span>}
        </span>
        <span className="xc-foot">
          {s.access?.active ? <span className="xc-price owned"><Icon name="check" size={14} /> {noEndShown(s.access) ? "Free access" : `Active · ${daysLeft(s.access.valid_until)} days left`}</span>
            : s.admin_view ? <span className="xc-price owned">All open to you</span>
            : s.is_free || free ? <span className="xc-price">Free</span>
            : <span className="xc-price">
                {s.offer_price_paise != null && <s>{rupees(s.price_paise)}</s>}
                <b>{rupees(s.offer_price_paise ?? s.price_paise)}</b>
              </span>}
          <span className="xc-open">{s.access?.active || s.admin_view ? "Open" : "View pack"} →</span>
        </span>
      </span>
    </Link>
  );
}
