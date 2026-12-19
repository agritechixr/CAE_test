"use client";

// The daily quiz page: today's quiz, and the earlier days kept on the site, chosen with a row of chips.
import { useEffect, useState } from "react";
import DailyQuiz, { resultKey } from "@/components/DailyQuiz";
import { quiz } from "@/lib/practice";

const label = (date: string, i: number) =>
  i === 0 ? "Today" : i === 1 ? "Yesterday"
    : new Date(`${date}T00:00:00`).toLocaleDateString("en-IN", { weekday: "short", day: "numeric", month: "short" });

function done(date: string): string | null {
  try {
    const saved = JSON.parse(localStorage.getItem(resultKey(date)) ?? "null") as { result: { score: number; total: number } } | null;
    return saved ? `${saved.result.score}/${saved.result.total}` : null;
  } catch { return null; }
}

export default function QuizDays() {
  const [days, setDays] = useState<string[]>([]);
  const [picked, setPicked] = useState<string | null>(null);
  const [scores, setScores] = useState<Record<string, string | null>>({});

  useEffect(() => {
    quiz.days().then((d) => { setDays(d); setScores(Object.fromEntries(d.map((x) => [x, done(x)]))); }).catch(() => {});
  }, [picked]);

  const current = picked ?? days[0] ?? null;
  return (
    <>
      {days.length > 1 && (
        <div className="filters" role="tablist" aria-label="Quiz day">
          {days.map((d, i) => (
            <button key={d} type="button" role="tab" aria-selected={current === d}
              className={`chip${current === d ? " active" : ""}`} onClick={() => setPicked(d)}>
              {label(d, i)}{scores[d] ? <span className="chip-count">✓ {scores[d]}</span> : null}
            </button>
          ))}
        </div>
      )}
      {current && <DailyQuiz key={current} date={current} isToday={current === days[0]} />}
    </>
  );
}
