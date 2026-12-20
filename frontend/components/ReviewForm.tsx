"use client";

import { useEffect, useState } from "react";
import { ApiError } from "@/lib/auth";
import { reviews, type MyReview } from "@/lib/insights";

const STATUS = { pending: "Waiting for a check before it is shown", approved: "Shown on the home page", rejected: "Not shown" };

/** A student's own review of the site, after at least one finished test. Shown publicly only once an admin approves
 *  it, with first name and initial only. Editing it sends it back for checking. */
export default function ReviewForm() {
  const [mine, setMine] = useState<MyReview | null>(null);
  const [rating, setRating] = useState(0);
  const [text, setText] = useState("");
  const [open, setOpen] = useState(false);
  const [busy, setBusy] = useState(false);
  const [msg, setMsg] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    reviews.mine().then((m) => {
      setMine(m);
      if (m.review) { setRating(m.review.rating); setText(m.review.text); }
    }).catch(() => setMine(null));
  }, []);

  if (!mine || !mine.can_review) return null;
  const r = mine.review;

  async function save(e: React.FormEvent) {
    e.preventDefault();
    if (!rating) { setError("Choose a rating from 1 to 5 stars."); return; }
    setBusy(true); setError(null); setMsg(null);
    try {
      setMine(await reviews.save({ rating, text }));
      setOpen(false);
      setMsg("Thank you! Your review will appear once it has been checked.");
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not save your review.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="card review-form">
      <div className="row-between">
        <div>
          <h3>{r ? "Your review" : "How are the tests helping you?"}</h3>
          {r && !open ? (
            <p className="small"><span className="stars" aria-label={`${r.rating} of 5`}>{"★".repeat(r.rating)}{"☆".repeat(5 - r.rating)}</span>{" "}
              “{r.text}” <span className="muted">· {STATUS[r.status]}</span></p>
          ) : !open && <p className="muted small">Write a short, honest review. Other students will see your first name and
            initial, your exam and how many tests you have taken.</p>}
        </div>
        {!open && <button type="button" className="button secondary small" onClick={() => setOpen(true)}>{r ? "Edit" : "Write a review"}</button>}
      </div>
      {open && (
        <form onSubmit={save} className="form">
          <div className="star-pick" role="radiogroup" aria-label="Rating">
            {[1, 2, 3, 4, 5].map((n) => (
              <button type="button" key={n} role="radio" aria-checked={rating === n} aria-label={`${n} star${n > 1 ? "s" : ""}`}
                className={n <= rating ? "on" : undefined} onClick={() => setRating(n)}>★</button>
            ))}
          </div>
          <label>
            Your review
            <textarea rows={3} minLength={20} maxLength={600} required value={text} onChange={(e) => setText(e.target.value)}
              placeholder="What helped you, and what could be better?" />
            <span className="muted small">{text.trim().length}/600 · at least 20 characters</span>
          </label>
          <div className="row-gap">
            <button className="button small" disabled={busy}>{busy ? "Saving…" : "Send review"}</button>
            <button type="button" className="button secondary small" onClick={() => setOpen(false)}>Cancel</button>
          </div>
        </form>
      )}
      {msg && <p className="success small">{msg}</p>}
      {error && <p className="error small">{error}</p>}
    </section>
  );
}
