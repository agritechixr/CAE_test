"use client";

// Home page: a small card for the daily quiz; the questions themselves are on /daily-quiz.
import Link from "next/link";
import { useEffect, useState } from "react";
import { dayBefore, readStreak, resultKey } from "@/components/DailyQuiz";
import Icon from "@/components/Icon";
import { quiz } from "@/lib/practice";

export default function DailyQuizCard() {
  const [date, setDate] = useState<string | null>(null);
  const [score, setScore] = useState<string | null>(null);
  const [streak, setStreak] = useState(0);

  useEffect(() => {
    quiz.days().then(([today]) => {
      setDate(today);
      try {
        const saved = JSON.parse(localStorage.getItem(resultKey(today)) ?? "null") as { result: { score: number; total: number } } | null;
        if (saved) setScore(`${saved.result.score} of ${saved.result.total}`);
      } catch { /* ignore */ }
      const s = readStreak();
      if (s && (s.last === today || s.last === dayBefore(today))) setStreak(s.count);
    }).catch(() => {});
  }, []);

  if (!date) return null;
  return (
    <section className="home-section">
      <Link href="/daily-quiz" className="card lift quiz-card">
        <span className="quiz-card-icon"><Icon name="target" size={24} /></span>
        <span className="quiz-card-text">
          <b>Today&apos;s quiz</b>
          <span className="muted small">
            {score ? `Done today: you got ${score} right. New questions at midnight.`
              : "5 previous-year questions with solutions, new every day. Free, no login needed."}
          </span>
        </span>
        {streak > 0 && <span className="quiz-streak"><Icon name="flame" size={15} /> {streak}-day streak</span>}
        <span className="button small">{score ? "See answers" : "Start the quiz"} →</span>
      </Link>
    </section>
  );
}
