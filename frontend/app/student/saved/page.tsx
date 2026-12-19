"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import MathText from "@/components/MathText";
import { ApiError } from "@/lib/auth";
import { LETTERS, saved, type SavedItem, type SavedPage } from "@/lib/practice";
import { num } from "@/lib/tests";

/** One saved question as a practice card: try it, then show the answer and solution. */
function SavedCard({ q, onRemove }: { q: SavedItem; onRemove: () => void }) {
  const [shown, setShown] = useState(false);
  const [chosen, setChosen] = useState<number | null>(null);
  return (
    <li className="card review">
      <div className="row-between">
        <span className="muted small">{q.exam_name} · {q.subject}{q.topic ? ` › ${q.topic}` : ""}</span>
        <button type="button" className="link small" onClick={onRemove}>Remove</button>
      </div>
      <MathText text={q.stem} />
      {q.type === "NAT" ? (
        shown && (
          <p>Correct: <b>{q.nat_answer_min === q.nat_answer_max ? num(q.nat_answer_min) : `${num(q.nat_answer_min)} to ${num(q.nat_answer_max)}`}</b>
            {q.nat_unit ? ` ${q.nat_unit}` : ""}</p>
        )
      ) : (
        <ul className="review-options">
          {q.options.map((o) => {
            const right = shown && q.correct_positions.includes(o.position);
            const wrong = shown && chosen === o.position && !right;
            return (
              <li key={o.position} className={`${right ? "right" : ""} ${wrong ? "wrong" : ""} ${!shown ? "pickable" : ""}`}
                onClick={() => !shown && setChosen(o.position)}>
                <span className="option-letter">({LETTERS[o.position]})</span>
                <MathText text={o.content} />
                <span className="small tag">{right && "Correct answer"}{!shown && chosen === o.position && "Your choice"}{wrong && "Your choice"}</span>
              </li>
            );
          })}
        </ul>
      )}
      {!shown ? (
        <button type="button" className="button secondary small" onClick={() => setShown(true)}>Show answer</button>
      ) : q.solution ? (
        <details open><summary>Solution</summary><MathText text={q.solution} /></details>
      ) : <p className="muted small">No worked solution for this question yet.</p>}
      <p className="muted small">
        From {q.attempt_id ? <Link href={`/student/results/${q.attempt_id}`}>{q.test_title}</Link> : q.test_title}
        {" "}· saved {new Date(q.saved_at).toLocaleDateString("en-IN", { day: "numeric", month: "short" })}
      </p>
    </li>
  );
}

export default function SavedQuestionsPage() {
  const [subject, setSubject] = useState<string | null>(null);
  const [page, setPage] = useState(1);
  const [data, setData] = useState<SavedPage | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(() => {
    saved.list(subject, page).then(setData)
      .catch((err) => setError(err instanceof ApiError ? err.message : "Could not load your saved questions."));
  }, [subject, page]);
  useEffect(load, [load]);

  const remove = (id: number) => saved.remove(id).then(load).catch(() => setError("Could not remove the question."));
  const pages = data ? Math.max(1, Math.ceil(data.total / 20)) : 1;
  const subjects = data ? Object.entries(data.subjects).sort((a, b) => b[1] - a[1]) : [];
  const all = subjects.reduce((n, [, c]) => n + c, 0);

  return (
    <>
      <p className="muted breadcrumb"><Link href="/student">My dashboard</Link> › Saved questions</p>
      <h1>My saved questions</h1>
      <p className="muted">Questions you saved from your test results. Try each one again, then check the answer.
        Save more with <b>☆ Save</b> in any result&apos;s &ldquo;Questions and solutions&rdquo;.</p>
      {subjects.length > 1 && (
        <div className="filters">
          <button type="button" className={`chip${subject === null ? " active" : ""}`} onClick={() => { setSubject(null); setPage(1); }}>
            All <span className="chip-count">{all}</span>
          </button>
          {subjects.map(([name, n]) => (
            <button key={name} type="button" className={`chip${subject === name ? " active" : ""}`}
              onClick={() => { setSubject(name); setPage(1); }}>
              {name} <span className="chip-count">{n}</span>
            </button>
          ))}
        </div>
      )}
      {error && <p className="error">{error}</p>}
      {!data ? <p className="muted">Loading…</p> : data.items.length === 0 ? (
        <div className="card">
          <p>No saved questions yet.</p>
          <p className="muted small">After a test, open its result and press ☆ Save on the questions you want to revise.</p>
          <Link className="button small" href="/student/performance">Go to my results</Link>
        </div>
      ) : (
        <ul className="message-list">
          {data.items.map((q) => <SavedCard key={q.id} q={q} onRemove={() => remove(q.id)} />)}
        </ul>
      )}
      {pages > 1 && (
        <div className="actions">
          <button className="button secondary small" disabled={page <= 1} onClick={() => setPage(page - 1)}>Previous</button>
          <span className="muted small">Page {page} of {pages}</span>
          <button className="button secondary small" disabled={page >= pages} onClick={() => setPage(page + 1)}>Next</button>
        </div>
      )}
    </>
  );
}
