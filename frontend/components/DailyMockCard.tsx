"use client";

// Today's free GATE AG mock: open to everyone signed in from 10 AM to midnight; a new one each day.
import Link from "next/link";
import { useEffect, useState } from "react";
import Icon from "@/components/Icon";
import { type DailyMock, free } from "@/lib/free";

export default function DailyMockCard() {
  const [m, setM] = useState<DailyMock | null>(null);
  useEffect(() => { free.dailyMock().then(setM).catch(() => setM(null)); }, []);
  if (!m) return null;
  const kind = m.kind === "previous_year" ? "Previous-year paper" : "Full-length mock";
  return (
    <section className="card daily-mock" aria-label="Today's free GATE AG mock">
      <span className="badge ok">Free today · {m.open ? "open till midnight" : "opens at 10 AM"}</span>
      <h2><Icon name="gift" size={20} className="accent" /> Today&apos;s free {m.exam_name} mock</h2>
      <p><b>{m.title}</b></p>
      <p className="muted small">{kind} · {m.question_count} questions · {m.duration_minutes} min · score, solutions and
        your rank. A new one every day at 10 AM.</p>
      {m.open
        ? <Link className="button" href={`/student/tests/${m.slug}`}>Start the free mock →</Link>
        : <p className="small">Come back at 10 AM. Meanwhile, <Link href="/try/GATE_AG">try 10 GATE AG questions →</Link></p>}
    </section>
  );
}
