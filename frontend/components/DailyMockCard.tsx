"use client";

// Today's free GATE AG mock: open to everyone signed in from 10 AM to midnight; a new one each day.
import Link from "next/link";
import { useEffect, useState } from "react";
import Icon from "@/components/Icon";
import { type DailyMock, free } from "@/lib/free";
import { useMine } from "@/lib/mine";

export default function DailyMockCard({ initial }: { initial?: DailyMock | null }) {
  const [m, setM] = useState<DailyMock | null>(initial ?? null); // given by the server: the page does not jump
  const mine = useMine();
  useEffect(() => { if (initial === undefined) free.dailyMock().then(setM).catch(() => setM(null)); }, [initial]);
  if (!m) return null;
  const kind = m.kind === "previous_year" ? "Previous-year paper" : "Full-length mock";
  return (
    <section className="card daily-mock" aria-label="Today's free GATE AG mock">
      <span className="badge ok">Free today · {m.open ? "open till midnight" : "opens at 10 AM"}</span>
      <h2><Icon name="gift" size={20} className="accent" /> Today&apos;s free {m.exam_name} mock</h2>
      <p><b>{m.title}</b></p>
      <p className="muted small">{kind} · {m.question_count} questions · {m.duration_minutes} min · score, solutions and
        your rank. A new one every day at 10 AM.</p>
      {!m.open ? (
        <p className="small">Come back at 10 AM. Meanwhile, <Link href="/try/GATE_AG">try 10 GATE AG questions →</Link></p>
      ) : mine?.loggedIn ? (
        <Link className="button" href={`/student/tests/${m.slug}`}>Start the free mock →</Link>
      ) : (
        <>
          <p className="small">A free account is needed for the mock (your score and rank are saved to it).</p>
          <p className="first-visit-actions">
            <Link className="button" href={`/signup?next=${encodeURIComponent(`/student/tests/${m.slug}`)}`}>Sign up free and start</Link>
            <Link className="button secondary" href={`/login?next=${encodeURIComponent(`/student/tests/${m.slug}`)}`}>Log in</Link>
          </p>
        </>
      )}
    </section>
  );
}
