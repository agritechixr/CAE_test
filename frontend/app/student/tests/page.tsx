"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { ApiError, auth, type MyExams } from "@/lib/auth";
import TestCardView from "@/components/TestCard";
import { KIND_LABEL, tests, type TestCard, type TestKind } from "@/lib/tests";
import { useRequireUser } from "@/lib/useUser";

const ORDER: TestKind[] = ["full_length", "previous_year", "subject_wise", "topic_wise"];

export default function TestsPage() {
  const { user } = useRequireUser();
  const [mine, setMine] = useState<MyExams | null>(null);
  const [exam, setExam] = useState("");
  const [items, setItems] = useState<TestCard[] | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (user) auth.myExams().then(setMine).catch(() => setMine({ primary_exam: null, examinations: [] }));
  }, [user]);

  useEffect(() => {
    if (!user) return;
    setItems(null);
    tests.list(exam || undefined).then(setItems).catch((err) => setError(err instanceof ApiError ? err.message : "Could not load tests."));
  }, [user, exam]);

  if (!user) return <p className="muted">Loading…</p>;

  return (
    <>
      <p className="muted breadcrumb"><Link href="/student">Dashboard</Link> › Mock tests</p>
      <h1>Mock tests</h1>
      {mine && mine.examinations.length > 0 && (
        <div className="filters">
          <select aria-label="Examination" value={exam} onChange={(e) => setExam(e.target.value)}>
            <option value="">All my examinations</option>
            {mine.examinations.map((e) => <option key={e.code} value={e.code}>{e.short_name}</option>)}
          </select>
        </div>
      )}
      {error && <p className="error">{error}</p>}
      {!items ? <p className="muted">Loading…</p> : items.length === 0 ? (
        <div className="card">
          <p>No tests are open for {exam ? "this examination" : "your examinations"} yet.</p>
          {mine && mine.examinations.length === 0 && <Link href="/student/exams">Choose your examinations</Link>}
        </div>
      ) : (
        ORDER.filter((k) => items.some((t) => t.kind === k)).map((k) => (
          <section key={k}>
            <h2>{KIND_LABEL[k]}{k === "previous_year" ? "s" : k === "full_length" ? " mock tests" : "s"}</h2>
            <div className="grid">{items.filter((t) => t.kind === k).map((t) => <TestCardView key={t.slug} t={t} />)}</div>
          </section>
        ))
      )}
    </>
  );
}
