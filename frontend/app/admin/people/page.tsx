"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import FollowUp from "@/components/FollowUp";
import OwnerGate from "@/components/OwnerGate";
import ReadyMessage from "@/components/ReadyMessage";
import { ApiError, preparingLabel } from "@/lib/auth";
import { ago, owner, rupees, type PeoplePage } from "@/lib/owner";

const SHOWS: { key: string; label: string }[] = [
  { key: "all", label: "Everyone" }, { key: "leads", label: "Leads to offer" },
  { key: "checkout", label: "Checkout not finished" }, { key: "customers", label: "Customers" },
  { key: "new", label: "New this week" }, { key: "active", label: "Active this week" },
  { key: "no_test", label: "No test yet" }, { key: "inactive", label: "Inactive 30+ days" },
];
const SORTS: { key: string; label: string }[] = [
  { key: "last_active", label: "Last active" }, { key: "lead", label: "Best lead" },
  { key: "signed_up", label: "Newest" }, { key: "spent", label: "Spent most" }, { key: "tests", label: "Most tests" },
];

export default function PeoplePageView() {
  const [show, setShow] = useState("all");
  const [sort, setSort] = useState("last_active");
  const [q, setQ] = useState("");
  const [query, setQuery] = useState("");
  const [data, setData] = useState<PeoplePage | null>(null);
  const [error, setError] = useState<{ msg: string; gate: boolean } | null>(null);

  useEffect(() => {
    const s = new URLSearchParams(window.location.search).get("show");
    if (s && SHOWS.some((x) => x.key === s)) setShow(s);
  }, []);
  useEffect(() => {
    const t = setTimeout(() => setQuery(q), 300);
    return () => clearTimeout(t);
  }, [q]);
  useEffect(() => {
    owner.people(query, show, sort).then((d) => { setData(d); setError(null); })
      .catch((err) => setError(err instanceof ApiError
        ? { msg: err.message, gate: err.status === 403 } : { msg: "Could not load the list.", gate: false }));
  }, [query, show, sort]);

  if (error?.gate) return <OwnerGate message={error.msg} />;
  return (
    <>
      <div className="owner-head">
        <h1>Student progress</h1>
        <a className="button secondary small" href={owner.csvUrl(show)}>⬇ Download this list (CSV)</a>
      </div>
      <p className="muted">Every student with what they did: visits, tests, scores, purchases and checkouts they did not
        finish. Open a name for the full history. Click an email address to choose a ready message for that student.</p>
      <div className="filters">
        {SHOWS.map((s) => (
          <button key={s.key} type="button" className={`chip${show === s.key ? " active" : ""}`} onClick={() => setShow(s.key)}>
            {s.label}{data ? <span className="chip-count">{data.counts[s.key] ?? 0}</span> : null}
          </button>
        ))}
      </div>
      <div className="filters">
        <input type="search" placeholder="Search name, email or mobile" value={q} onChange={(e) => setQ(e.target.value)} aria-label="Search" />
        <select value={sort} onChange={(e) => setSort(e.target.value)} aria-label="Sort">
          {SORTS.map((s) => <option key={s.key} value={s.key}>Sort: {s.label}</option>)}
        </select>
      </div>
      {error && <p className="error">{error.msg}</p>}
      {!data ? <p className="muted">Loading…</p> : data.items.length === 0 ? <p className="muted">No one here yet.</p> : (
        <div className="table-wrap">
          <table className="table small people-table">
            <thead>
              <tr><th>Student</th><th>Exam</th><th>Last active</th><th>Tests</th><th>Best score</th><th>Bought</th><th>Notes</th><th>Contact</th></tr>
            </thead>
            <tbody>
              {data.items.map((p) => (
                <tr key={p.id}>
                  <td>
                    <Link href={`/admin/people/${p.id}`}><b>{p.name}</b></Link>
                    <div className="muted"><ReadyMessage to={p} label={p.email} className="link" /><br />{p.phone}</div>
                  </td>
                  <td>{p.primary_exam?.replaceAll("_", " ") ?? "—"}
                    {p.preparing && <div className="muted">preparing: {preparingLabel(p.preparing)}</div>}</td>
                  <td>{ago(p.last_active)}<div className="muted">joined {ago(p.signed_up)}</div></td>
                  <td>{p.tests_finished}{p.tests_started > p.tests_finished ? <span className="muted"> (+{p.tests_started - p.tests_finished} open)</span> : null}</td>
                  <td>{p.best_pct !== null ? `${p.best_pct}%` : "—"}</td>
                  <td>{p.paid_orders ? <>{rupees(p.spent_paise)}<div className="muted">{p.packs.join(", ")}</div></> : "—"}</td>
                  <td>
                    {p.tags.map((t) => <span key={t} className={`tag tag-${t.split(" ")[0].toLowerCase()}`}>{t}</span>)}
                    {p.unpaid_checkouts.length > 0 && !p.paid_orders && <div className="muted">Tried: {p.unpaid_checkouts.join(", ")}</div>}
                  </td>
                  <td><FollowUp p={p} /></td>
                </tr>
              ))}
            </tbody>
          </table>
          {data.total > data.items.length && <p className="muted small">Showing the first {data.items.length} of {data.total}. Search to narrow down.</p>}
        </div>
      )}
    </>
  );
}
