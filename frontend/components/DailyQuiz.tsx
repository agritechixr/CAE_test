"use client";

// The daily quiz: five free previous-year questions a day, the same for everyone. Answers are checked on the
// server; the visitor's results and day streak are kept in this browser only. Shown on /daily-quiz.
import Link from "next/link";
import { useEffect, useState } from "react";
import MathText from "@/components/MathText";
import { ApiError } from "@/lib/auth";
import { LETTERS, quiz, type DailyQuiz as Quiz, type QuizResult } from "@/lib/practice";
import Icon from "@/components/Icon";

const STREAK = "daily-quiz-streak";
export const resultKey = (date: string) => `daily-quiz:${date}`;

export function dayBefore(date: string) {
  const d = new Date(`${date}T00:00:00Z`);
  d.setUTCDate(d.getUTCDate() - 1);
  return d.toISOString().slice(0, 10);
}

export function readStreak(): { last: string; count: number } | null {
  try { return JSON.parse(localStorage.getItem(STREAK) ?? "null"); } catch { return null; }
}

function bumpStreak(date: string): number {
  const s = readStreak();
  const count = s?.last === date ? s.count : s?.last === dayBefore(date) ? s.count + 1 : 1;
  try { localStorage.setItem(STREAK, JSON.stringify({ last: date, count })); } catch { /* private mode */ }
  return count;
}

export default function DailyQuiz({ date, isToday }: { date: string | null; isToday: boolean }) {
  const [q, setQ] = useState<Quiz | null>(null);
  const [chosen, setChosen] = useState<Record<string, number>>({});
  const [result, setResult] = useState<QuizResult | null>(null);
  const [streak, setStreak] = useState(0);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    setQ(null); setResult(null); setChosen({}); setError(null);
    quiz.day(date).then((data) => {
      setQ(data);
      try {
        const saved = JSON.parse(localStorage.getItem(resultKey(data.date)) ?? "null") as
          { result: QuizResult; chosen: Record<string, number> } | null;
        if (saved) { setResult(saved.result); setChosen(saved.chosen); }
      } catch { /* ignore */ }
      const s = readStreak();
      if (s && (s.last === data.date || s.last === dayBefore(data.date))) setStreak(s.count);
    }).catch(() => setError("Could not load this quiz. Please refresh the page."));
  }, [date]);

  if (!q) return error ? <p className="error">{error}</p> : <p className="muted">Loading…</p>;
  if (q.questions.length === 0) return <p className="muted">No quiz for this day.</p>;

  const check = () => {
    setBusy(true);
    setError(null);
    quiz.check(q.date, Object.fromEntries(q.questions.map((x) => [x.id, chosen[x.id] ?? null])))
      .then((r) => {
        setResult(r);
        if (isToday) setStreak(bumpStreak(q.date));
        try { localStorage.setItem(resultKey(q.date), JSON.stringify({ result: r, chosen })); } catch { /* ignore */ }
      })
      .catch((err) => setError(err instanceof ApiError ? err.message : "Could not check the answers. Try again."))
      .finally(() => setBusy(false));
  };

  const answers = Object.fromEntries((result?.answers ?? []).map((a) => [a.id, a]));
  const answered = Object.keys(chosen).length;
  const day = new Date(`${q.date}T00:00:00`).toLocaleDateString("en-IN", { day: "numeric", month: "long" });

  return (
    <section className="daily-quiz" aria-labelledby="daily-quiz-title">
      <div className="row-between">
        <h2 id="daily-quiz-title">{isToday ? "Today" : day}{isToday && <span className="muted small"> · {day}</span>}</h2>
        {streak > 0 && <span className="quiz-streak"><Icon name="flame" size={15} /> {streak}-day streak</span>}
      </div>
      {result && (
        <div className="card quiz-score">
          <b>You got {result.score} of {result.total} right.</b>{" "}
          {result.score === result.total ? "Excellent! " : ""}{isToday ? "Come back tomorrow for five new questions. " : ""}
          <Link href="/demo">Try a full free test →</Link>
        </div>
      )}
      <ol className="quiz-list">
        {q.questions.map((x) => {
          const a = answers[x.id];
          return (
            <li key={x.id} className="card">
              <span className="muted small">{x.exam}</span>
              <MathText text={x.stem} />
              <ul className="review-options">
                {x.options.map((o) => {
                  const mine = chosen[x.id] === o.position;
                  const right = a && a.correct_position === o.position;
                  const wrong = a && mine && !right;
                  return (
                    <li key={o.position} className={`${right ? "right" : ""} ${wrong ? "wrong" : ""} ${!a ? "pickable" : ""} ${mine && !a ? "picked" : ""}`}
                      onClick={() => !result && setChosen((c) => ({ ...c, [x.id]: o.position }))}
                      role={!result ? "button" : undefined} tabIndex={!result ? 0 : undefined}
                      onKeyDown={(e) => { if (!result && (e.key === "Enter" || e.key === " ")) { e.preventDefault(); setChosen((c) => ({ ...c, [x.id]: o.position })); } }}>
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
