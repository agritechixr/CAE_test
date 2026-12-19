"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import FollowUp from "@/components/FollowUp";
import OwnerGate from "@/components/OwnerGate";
import { ApiError } from "@/lib/auth";
import { ago, owner, rupees, when, type PersonDetail } from "@/lib/owner";

export default function PersonPage() {
  const { id } = useParams<{ id: string }>();
  const [p, setP] = useState<PersonDetail | null>(null);
  const [error, setError] = useState<{ msg: string; gate: boolean } | null>(null);

  useEffect(() => {
    owner.person(id).then(setP).catch((err) => setError(err instanceof ApiError
      ? { msg: err.message, gate: err.status === 403 } : { msg: "Could not load this student.", gate: false }));
  }, [id]);

  if (error?.gate) return <OwnerGate message={error.msg} />;
  if (error) return <p className="error">{error.msg}</p>;
  if (!p) return <p className="muted">Loading…</p>;
  return (
    <>
      <p><Link href="/admin/people">← People</Link></p>
      <div className="owner-head">
        <h1>{p.name}</h1>
        <FollowUp p={p} />
      </div>
      <p>
        {p.tags.map((t) => <span key={t} className={`tag tag-${t.split(" ")[0].toLowerCase()}`}>{t}</span>)}
        {!p.is_active && <span className="tag">Account disabled</span>}
      </p>
      {p.lead_score > 0 && (
        <div className="card owner-card lead-box">
          <b>Good person to offer</b> (interest {p.lead_score}/100+): {p.lead_reasons.join(" · ")}
        </div>
      )}
      <section className="owner-tiles">
        <div className="stat"><span>Email</span><b className="small-b">{p.email}</b><small className="muted">{p.email_verified ? "✓ verified" : "not verified"}</small></div>
        <div className="stat"><span>Mobile</span><b className="small-b">{p.phone}</b><small className="muted">{p.phone_verified ? "✓ verified" : "not verified"}</small></div>
        <div className="stat"><span>Exams</span><b className="small-b">{p.exams.map((e) => e.replaceAll("_", " ")).join(", ") || "—"}</b><small className="muted">main: {p.primary_exam?.replaceAll("_", " ") ?? "—"}</small></div>
        <div className="stat"><span>Joined</span><b className="small-b">{when(p.signed_up)}</b></div>
        <div className="stat"><span>Last login</span><b className="small-b">{ago(p.last_login)}</b><small className="muted">last page seen {ago(p.last_seen)}</small></div>
        <div className="stat"><span>Tests</span><b>{p.tests_finished}</b><small className="muted">finished · best {p.best_pct ?? "—"}% · average {p.avg_pct ?? "—"}%</small></div>
        <div className="stat"><span>Spent</span><b>{rupees(p.spent_paise)}</b><small className="muted">{p.paid_orders} order{p.paid_orders === 1 ? "" : "s"}</small></div>
        <div className="stat"><span>Page views</span><b>{p.page_views}</b><small className="muted">{p.question_reports} question reports</small></div>
      </section>

      <section className="card owner-card">
        <h2>Orders and checkouts</h2>
        {p.orders.length === 0 ? <p className="muted small">Never started a purchase.</p> : (
          <div className="table-wrap"><table className="table small">
            <thead><tr><th>Started</th><th>Pack</th><th>Amount</th><th>Status</th></tr></thead>
            <tbody>{p.orders.map((o, i) => (
              <tr key={i}><td>{when(o.at)}</td><td>{o.pack}</td>
                <td>{rupees(o.amount_paise)}{o.discount_paise ? <span className="muted"> (−{rupees(o.discount_paise)})</span> : null}</td>
                <td>{o.status === "paid" ? `✓ Paid ${when(o.paid_at)}` : o.status === "created" ? "… Not paid" : o.status}
                  {o.provider === "fake" && <span className="muted"> (test payment)</span>}
                  {o.failure_reason && <div className="muted">{o.failure_reason}</div>}</td></tr>
            ))}</tbody>
          </table></div>
        )}
        {p.packs_access.length > 0 && <>
          <h3 className="small">Pack access</h3>
          <ul className="feed">{p.packs_access.map((e, i) => (
            <li key={i}>{e.pack} · {e.source} · {e.active ? `active until ${when(e.valid_until)}` : `ended ${when(e.valid_until)}`}</li>
          ))}</ul>
        </>}
      </section>

      <section className="card owner-card">
        <h2>Tests</h2>
        {p.attempts.length === 0 ? <p className="muted small">No tests yet.</p> : (
          <div className="table-wrap"><table className="table small">
            <thead><tr><th>Test</th><th>Started</th><th>Status</th><th>Score</th><th>Right / wrong</th></tr></thead>
            <tbody>{p.attempts.map((a) => (
              <tr key={a.id}><td>{a.test}</td><td>{when(a.started_at)}</td>
                <td>{a.status === "in_progress" ? "In progress" : a.status === "auto_submitted" ? "Time ran out" : "Submitted"}</td>
                <td>{a.score !== null && a.max_score ? `${a.score} / ${a.max_score} (${Math.round((a.score / a.max_score) * 100)}%)` : "—"}</td>
                <td>{a.correct ?? "—"} / {a.incorrect ?? "—"}</td></tr>
            ))}</tbody>
          </table></div>
        )}
      </section>

      {p.messages.length > 0 && (
        <section className="card owner-card">
          <h2>Messages they sent</h2>
          <ul className="feed">{p.messages.map((m, i) => (
            <li key={i}><span className="muted small">{when(m.at)}{m.handled ? " · done" : " · new"}</span><p className="message-body">{m.message}</p></li>
          ))}</ul>
        </section>
      )}

      <section className="card owner-card">
        <h2>Pages visited (latest {p.visits.length})</h2>
        {p.visits.length === 0 ? <p className="muted small">No visits recorded while logged in.</p> : (
          <ul className="feed visits">{p.visits.map((v, i) => (
            <li key={i}><span className="muted small">{when(v.at)}</span> <code>{v.path}</code>
              <span className="muted small"> · {v.device}{v.referrer ? ` · from ${v.referrer}` : ""}</span></li>
          ))}</ul>
        )}
      </section>
    </>
  );
}
