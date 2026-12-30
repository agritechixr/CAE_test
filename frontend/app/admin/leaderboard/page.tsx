"use client";

import Link from "next/link";
import { Fragment, useEffect, useState } from "react";
import OwnerGate from "@/components/OwnerGate";
import { ApiError } from "@/lib/auth";
import { owner, when, type Leaderboard, type LeaderTest } from "@/lib/owner";

const PERIODS = [
  { key: "today", label: "Today" }, { key: "yesterday", label: "Yesterday" }, { key: "week", label: "Last 7 days" },
  { key: "month", label: "Last 30 days" }, { key: "all", label: "All time" },
];
const MEDALS = ["🥇", "🥈", "🥉"];
const round = (n: number) => Math.round(n * 100) / 100;
const time = (m: number) => (m < 60 ? `${m} min` : `${Math.floor(m / 60)} h ${m % 60} min`);
const pct = (n: number | null) => (n === null ? "—" : `${n}%`);

function note(t: LeaderTest) {
  if (!t.finished) return "Not finished yet";
  return [t.time_ran_out && "Time ran out", t.try > 1 && `Try ${t.try}, not counted in the rank`].filter(Boolean).join(" · ");
}

/** Who took tests in the chosen days and how they did; a click on a student opens their tests. */
export default function LeaderboardPage() {
  const [period, setPeriod] = useState("today");
  const [data, setData] = useState<Leaderboard | null>(null);
  const [open, setOpen] = useState<string | null>(null);
  const [error, setError] = useState<{ msg: string; gate: boolean } | null>(null);

  useEffect(() => {
    let current = true;
    owner.leaderboard(period).then((d) => { if (current) { setData(d); setError(null); } })
      .catch((err) => current && setError(err instanceof ApiError
        ? { msg: err.message, gate: err.status === 403 } : { msg: "Could not load the leaderboard.", gate: false }));
    return () => { current = false; };
  }, [period]);

  if (error?.gate) return <OwnerGate message={error.msg} />;
  return (
    <>
      <h1>Leaderboard</h1>
      <p className="muted">Students who took tests, best average score first. Click a student to see each test. Only the first
        try of a test counts for the rank.</p>
      <div className="filters">
        {PERIODS.map((p) => (
          <button key={p.key} type="button" className={`chip${period === p.key ? " active" : ""}`}
            onClick={() => { setPeriod(p.key); setOpen(null); }}>{p.label}</button>
        ))}
      </div>
      {error && <p className="error">{error.msg}</p>}
      {!data ? !error && <p className="muted">Loading…</p> : <>
        <section className="owner-tiles">
          <div className="stat"><span>Students</span><b>{data.students}</b></div>
          <div className="stat"><span>Tests completed</span><b>{data.finished}</b></div>
          <div className="stat"><span>Not finished yet</span><b>{data.open}</b></div>
          <div className="stat"><span>Average score</span><b>{pct(data.average)}</b></div>
        </section>
        {data.rows.length === 0 ? <p className="muted">No student took a test in these days.</p> : (
          <div className="table-wrap">
            <table className="table small people-table">
              <thead><tr><th>Rank</th><th>Student</th><th>Average</th><th>Best</th><th>Tests</th><th>Right / wrong</th><th>Time</th></tr></thead>
              <tbody>
                {data.rows.map((r) => {
                  const shown = open === r.user_id;
                  return (
                    <Fragment key={r.user_id}>
                      <tr>
                        <td>{r.rank ? MEDALS[r.rank - 1] ?? r.rank : "—"}</td>
                        <td>
                          <button type="button" className="link leader-name" aria-expanded={shown} onClick={() => setOpen(shown ? null : r.user_id)}>
                            <b>{r.name}</b> {shown ? "▴" : "▾"}
                          </button>
                        </td>
                        <td><b>{pct(r.average)}</b></td>
                        <td>{pct(r.best)}</td>
                        <td>{r.finished}{r.open > 0 && <span className="muted"> (+{r.open} open)</span>}</td>
                        <td>{r.correct} / {r.wrong}</td>
                        <td>{r.minutes ? time(r.minutes) : "—"}</td>
                      </tr>
                      {shown && (
                        <tr className="leader-tests">
                          <td colSpan={7}>
                            <ul className="plain-list">
                              {r.tests.map((t) => (
                                <li key={t.id}>
                                  <b>{t.test}</b> <span className="muted">({t.exam})</span>
                                  {t.finished && t.score !== null && t.max_score !== null && (
                                    <div>Score {round(t.score)} / {round(t.max_score)} (<b>{pct(t.pct)}</b>) · {t.correct ?? 0} right,{" "}
                                      {t.wrong ?? 0} wrong, {t.blank ?? 0} blank{t.minutes ? ` · ${time(t.minutes)}` : ""}</div>
                                  )}
                                  <div className="muted">{t.finished ? "Finished" : "Started"} {when(t.at)}{note(t) && ` · ${note(t)}`}</div>
                                </li>
                              ))}
                            </ul>
                            <Link href={`/admin/people/${r.user_id}`}>Open the full profile →</Link>
                          </td>
                        </tr>
                      )}
                    </Fragment>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </>}
    </>
  );
}
