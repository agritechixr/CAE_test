"use client";

// Ten questions to try without signing in (from the exam's free tests). Checked on the server; then an invitation
// to sign in for a full test with rank.
import Link from "next/link";
import { useEffect, useState } from "react";
import MathText from "@/components/MathText";
import { ApiError } from "@/lib/auth";
import { free } from "@/lib/free";
import { LETTERS, type DailyQuiz, type QuizResult } from "@/lib/practice";

export default function TryQuiz({ code, examName }: { code: string; examName: string }) {
  const [q, setQ] = useState<DailyQuiz | null>(null);
  const [chosen, setChosen] = useState<Record<string, number>>({});
  const [result, setResult] = useState<QuizResult | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    free.tryTen(code).then(setQ).catch(() => setError("Could not load the questions. Please refresh the page."));
  }, [code]);

  if (!q) return error ? <p className="error">{error}</p> : <p className="muted">Loading…</p>;
  if (q.questions.length === 0) return <p className="muted">No questions to try for {examName} yet. <Link href="/try">Choose another exam</Link>.</p>;

  const check = () => {
    setBusy(true);
    setError(null);
    free.checkTen(code, q.date, Object.fromEntries(q.questions.map((x) => [x.id, chosen[x.id] ?? null])))
      .then((r) => { setResult(r); window.scrollTo({ top: 0, behavior: "smooth" }); })
      .catch((err) => setError(err instanceof ApiError ? err.message : "Could not check the answers. Try again."))
      .finally(() => setBusy(false));
  };
  const answers = Object.fromEntries((result?.answers ?? []).map((a) => [a.id, a]));
  const answered = Object.keys(chosen).length;

  return (
    <section className="daily-quiz">
      {result && (
        <div className="card quiz-score try-score">
          <b>You got {result.score} of {result.total} right.</b>
          <p>Now take a <b>full {examName} test</b> in the real pattern and time: score, every solution and your
            all-India rank. It is free, you only need an account.</p>
          <p className="first-visit-actions">
            <Link className="button" href={`/signup?next=${encodeURIComponent(`/mock-tests/${code}`)}`}>Create a free account</Link>
            <Link className="button secondary" href={`/login?next=${encodeURIComponent(`/mock-tests/${code}`)}`}>Log in</Link>
          </p>
        </div>
      )}
      <ol className="quiz-list">
        {q.questions.map((x, i) => {
          const a = answers[x.id];
          return (
            <li key={x.id} className="card">
              <span className="muted small">Question {i + 1} of {q.questions.length}</span>
              <MathText text={x.stem} />
              <ul className="review-options">
                {x.options.map((o) => {
                  const mine = chosen[x.id] === o.position;
                  const right = a && a.correct_position === o.position;
                  const wrong = a && mine && !right;
                  const pick = () => !result && setChosen((c) => ({ ...c, [x.id]: o.position }));
                  return (
                    <li key={o.position} className={`${right ? "right" : ""} ${wrong ? "wrong" : ""} ${!a ? "pickable" : ""} ${mine && !a ? "picked" : ""}`}
                      onClick={pick} role={!result ? "button" : undefined} tabIndex={!result ? 0 : undefined}
                      onKeyDown={(e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); pick(); } }}>
                      <span className="option-letter">({LETTERS[o.position]})</span>
                      <MathText text={o.content} />
                      <span className="small tag">{right && "Correct answer"}{right && mine && " · "}{a && mine && "Your answer"}</span>
                    </li>
                  );
                })}
              </ul>
              {a?.solution && <details><summary>Solution</summary><MathText text={a.solution} /></details>}
            </li>
          );
        })}
      </ol>
      {error && <p className="error">{error}</p>}
      {!result && (
        <button type="button" className="button" onClick={check} disabled={busy || answered === 0}>
          {busy ? "Checking…" : `Check my answers (${answered}/${q.questions.length})`}
        </button>
      )}
    </section>
  );
}
