"use client";

import Link from "next/link";
import { useEffect, useMemo, useState } from "react";
import { ApiError } from "@/lib/auth";
import { daysLeft, rupees, series as api, type SeriesCard } from "@/lib/series";

/** Public catalogue: every active test series, grouped by examination. */
export default function SeriesCatalogue() {
  const [items, setItems] = useState<SeriesCard[] | null>(null);
  const [exam, setExam] = useState("");
  const [error, setError] = useState<string | null>(null);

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
      <p className="muted">One pack per exam for 1 year: every previous-year paper, full-length mock tests and chapter-wise
        tests, with new tests added during the year. Each exam also has one free test per section.</p>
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
        <div className="grid">{shown.map((s) => <SeriesTile key={s.slug} s={s} />)}</div>
      )}
    </>
  );
}

const plural = (x: number | undefined, word: string) => `${x ?? 0} ${word}${(x ?? 0) === 1 ? "" : "s"}`;

function SeriesTile({ s }: { s: SeriesCard }) {
  return (
    <div className="card series-card">
      <div className="row-between">
        <span className="badge">{s.exam_name}</span>
        {s.access?.active ? <span className="badge ok">Active · {daysLeft(s.access.valid_until)} days left</span>
          : s.admin_view && <span className="badge ok">Admin: all open</span>}
      </div>
      <h3><Link href={`/series/${s.slug}`}>{s.title}</Link></h3>
      <div className="muted small">
        {plural(s.contents?.previous_year, "PYQ paper")} · {plural(s.contents?.full_length, "full mock")} · {plural(s.contents?.chapter, "chapter test")}
        {s.free_tests > 0 && <> · {s.free_tests} free</>} · valid {s.validity_days >= 365 ? "1 year" : `${s.validity_days} days`}
      </div>
      <p className="price">
        {s.is_free ? "Free" : s.offer_price_paise != null
          ? <><s>{rupees(s.price_paise)}</s>{rupees(s.offer_price_paise)} <span className="badge free">Launch offer</span></>
          : rupees(s.price_paise)}
      </p>
      <Link className="button secondary small" href={`/series/${s.slug}`}>{s.access?.active || s.admin_view ? "Open" : "View tests"}</Link>
    </div>
  );
}
