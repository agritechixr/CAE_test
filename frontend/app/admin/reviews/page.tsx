"use client";

import { useCallback, useEffect, useState } from "react";
import { ApiError } from "@/lib/auth";
import { adminReviews, type AdminReviewPage, type ReviewStatus } from "@/lib/insights";

const TABS: { status: ReviewStatus; label: string }[] = [
  { status: "pending", label: "To check" }, { status: "approved", label: "Shown" }, { status: "rejected", label: "Not shown" },
];

export default function ReviewsAdmin() {
  const [status, setStatus] = useState<ReviewStatus>("pending");
  const [data, setData] = useState<AdminReviewPage | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(() => {
    adminReviews.list(status).then(setData).catch((err) => setError(err instanceof ApiError ? err.message : "Could not load reviews."));
  }, [status]);
  useEffect(load, [load]);

  const decide = (id: number, s: ReviewStatus) =>
    adminReviews.decide(id, s).then(load).catch((err) => setError(err instanceof ApiError ? err.message : "Could not update."));

  return (
    <>
      <h1>Student reviews</h1>
      <p className="muted">Students can write one review after finishing a test. A review shows on the home page
        (first name and initial only) only after you approve it; if the student edits it, it comes back here. Approve
        reviews as written: do not edit or invent them. Hide spam, abuse and personal details.</p>
      <div className="filters">
        {TABS.map((t) => (
          <button key={t.status} type="button" className={`chip${status === t.status ? " active" : ""}`} onClick={() => setStatus(t.status)}>
            {t.label}{data ? <span className="chip-count">{data.counts[t.status]}</span> : null}
          </button>
        ))}
      </div>
      {error && <p className="error">{error}</p>}
      {!data ? <p className="muted">Loading…</p> : data.items.length === 0 ? <p className="muted">No reviews here.</p> : (
        <ul className="message-list">
          {data.items.map((r) => (
            <li key={r.id} className="card">
              <div className="message-head">
                <b>{r.name}</b>
                <span className="stars">{"★".repeat(r.rating)}{"☆".repeat(5 - r.rating)}</span>
                <span className="muted small">{r.exam_code ?? "no exam"} · {r.tests_taken} tests · {new Date(r.updated_at).toLocaleString("en-IN", { dateStyle: "medium", timeStyle: "short" })}</span>
              </div>
              <p>{r.text}</p>
              <div className="row-gap">
                {r.status !== "approved" && <button type="button" className="button small" onClick={() => decide(r.id, "approved")}>Show on home page</button>}
                {r.status !== "rejected" && <button type="button" className="button secondary small" onClick={() => decide(r.id, "rejected")}>Don&apos;t show</button>}
              </div>
            </li>
          ))}
        </ul>
      )}
    </>
  );
}
