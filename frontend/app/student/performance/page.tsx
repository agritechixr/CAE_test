"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { PercentBars, TrendChart } from "@/components/Charts";
import { ApiError } from "@/lib/auth";
import { KIND_LABEL, num, tests, type Performance } from "@/lib/tests";
import { useRequireUser } from "@/lib/useUser";

const LEVEL: Record<string, string> = { strong: "▲ Strong", average: "● Average", weak: "▼ Needs work", too_few: "Too few questions" };

export default function PerformancePage() {
  const { user } = useRequireUser();
  const [p, setP] = useState<Performance | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    if (user) tests.performance().then(setP).catch((err) => setError(err instanceof ApiError ? err.message : "Could not load."));
  }, [user]);

  if (!p) return error ? <p className="error">{error}</p> : <p className="muted">Loading…</p>;
  const scored = p.attempts.filter((a) => a.percentage != null).slice().reverse();

  return (
    <>
      <p className="muted breadcrumb"><Link href="/student">Dashboard</Link> › My results</p>
      <h1>My results</h1>
      {p.attempts.length === 0 ? (
        <div className="card"><p>You have not taken a test yet.</p><Link className="button" href="/student/tests">See mock tests</Link></div>
      ) : (
        <>
          <div className="stats">
            <div className="stat"><span>Tests taken</span><b>{p.tests_taken}</b></div>
            <div className="stat"><span>Average score</span><b>{p.average_percentage == null ? "—" : `${p.average_percentage}%`}</b></div>
            <div className="stat"><span>Best score</span><b>{p.best_percentage == null ? "—" : `${p.best_percentage}%`}</b></div>
          </div>

          {scored.length > 1 && (
            <>
              <h2>Progress</h2>
              <div className="card">
                <TrendChart label="Score percentage in each test, oldest first"
                  points={scored.map((a) => ({ label: `${a.test_title} (${new Date(a.started_at).toLocaleDateString("en-IN")})`, value: a.percentage! }))} />
              </div>
            </>
          )}

          {p.subjects.length > 0 && (
            <>
              <h2>Subjects across all tests</h2>
              <div className="card">
                <PercentBars label="Accuracy by subject across all tests"
                  rows={p.subjects.map((s) => ({ name: s.name, value: s.accuracy, note: s.level !== "too_few" ? LEVEL[s.level] : undefined }))} />
              </div>
              <div className="table-wrap">
                <table>
                  <thead><tr><th>Subject</th><th>Questions</th><th>Attempted</th><th>Correct</th><th>Accuracy</th><th>Level</th></tr></thead>
                  <tbody>
                    {p.subjects.map((s) => (
                      <tr key={s.name}><td>{s.name}</td><td>{s.questions}</td><td>{s.attempted}</td><td>{s.correct}</td>
                        <td>{s.accuracy == null ? "—" : `${s.accuracy}%`}</td><td className={`level ${s.level}`}>{LEVEL[s.level]}</td></tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </>
          )}

          <h2>All attempts</h2>
          <div className="table-wrap">
            <table>
              <thead><tr><th>Test</th><th>Date</th><th>Score</th><th>Rank</th><th>Percentile</th><th></th></tr></thead>
              <tbody>
                {p.attempts.map((a) => (
                  <tr key={a.attempt_id}>
                    <td>{a.test_title}<br /><span className="muted small">{KIND_LABEL[a.kind]} · attempt {a.attempt_number}</span></td>
                    <td>{new Date(a.started_at).toLocaleDateString("en-IN", { dateStyle: "medium" })}</td>
                    <td>{a.status === "in_progress" ? "In progress" : !a.released ? "Awaiting answer key" : `${num(a.score)} / ${num(a.max_score)} (${a.percentage}%)`}</td>
                    <td>{a.rank != null ? `${a.rank} / ${a.candidates}` : "—"}</td>
                    <td>{a.percentile ?? "—"}</td>
                    <td>
                      {a.status === "in_progress"
                        ? <Link href={`/student/test/${a.attempt_id}`}>Resume</Link>
                        : <Link href={`/student/results/${a.attempt_id}`}>Result</Link>}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </>
      )}
    </>
  );
}
