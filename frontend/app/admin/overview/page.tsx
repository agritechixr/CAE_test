"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import FollowUp from "@/components/FollowUp";
import { BarList, DailyBars } from "@/components/OwnerCharts";
import OwnerGate from "@/components/OwnerGate";
import { ApiError } from "@/lib/auth";
import { ago, owner, rupees, when, type Daily, type Overview } from "@/lib/owner";

const PERIODS = [7, 30, 90];
const METRICS: { key: keyof Daily; label: string; money?: boolean }[] = [
  { key: "visitors", label: "Visitors" }, { key: "page_views", label: "Page views" },
  { key: "signups", label: "Sign-ups" }, { key: "tests", label: "Tests started" },
  { key: "orders", label: "Sales" }, { key: "revenue_paise", label: "Revenue", money: true },
];
const KIND_ICON: Record<string, string> = { signup: "🆕", login: "🔑", purchase: "💰", checkout: "🛒", test: "📝", message: "✉️" };
const DEVICE: Record<string, string> = { phone: "📱 Phone", tablet: "📟 Tablet", desktop: "💻 Computer" };

function Tile({ label, value, note, href, alert }: { label: string; value: React.ReactNode; note?: string; href?: string; alert?: boolean }) {
  const body = (
    <>
      <span>{label}</span>
      <b>{value}</b>
      {note && <small className="muted">{note}</small>}
    </>
  );
  return href
    ? <Link href={href} className={`stat owner-tile link${alert ? " alert" : ""}`}>{body}</Link>
    : <div className={`stat owner-tile${alert ? " alert" : ""}`}>{body}</div>;
}

export default function OverviewPage() {
  const [days, setDays] = useState(30);
  const [metric, setMetric] = useState<keyof Daily>("visitors");
  const [data, setData] = useState<Overview | null>(null);
  const [error, setError] = useState<{ msg: string; gate: boolean } | null>(null);

  const load = useCallback(() => {
    owner.overview(days).then((d) => { setData(d); setError(null); })
      .catch((err) => setError(err instanceof ApiError
        ? { msg: err.message, gate: err.status === 403 } : { msg: "Could not load the overview.", gate: false }));
  }, [days]);
  useEffect(() => {
    load();
    const t = setInterval(load, 60_000); // keeps "online now" and the feed fresh
    return () => clearInterval(t);
  }, [load]);

  if (error?.gate) return <OwnerGate message={error.msg} />;
  const k = data?.kpis;
  const m = METRICS.find((x) => x.key === metric)!;
  const f = data?.funnel;
  const pct = (a: number, b: number) => (b ? `${Math.round((a / b) * 100)}%` : "—");

  return (
    <>
      <div className="owner-head">
        <h1>Overview</h1>
        <div className="filters">
          {PERIODS.map((p) => (
            <button key={p} type="button" className={`chip${days === p ? " active" : ""}`} onClick={() => setDays(p)}>
              Last {p} days
            </button>
          ))}
          <button type="button" className="chip" onClick={load}>↻ Refresh</button>
        </div>
      </div>
      {data && <p className="muted small">Updated {when(data.generated_at)} · refreshes every minute · your own visits, admins and the testing account are not counted.</p>}
      {error && <p className="error">{error.msg}</p>}
      {!data || !k ? <p className="muted">Loading…</p> : (
        <>
          <section className="owner-tiles">
            <Tile label="Online now" value={<><span className="live-dot" aria-hidden /> {k.online_now}</>} note="last 5 minutes" />
            <Tile label="Visitors today" value={k.visitors_today} />
            <Tile label={`Visitors · ${days} days`} value={k.visitors_period.toLocaleString("en-IN")}
                  note={`${k.new_visitors_period} new · ${k.page_views_period.toLocaleString("en-IN")} page views`} />
            <Tile label={`Sign-ups · ${days} days`} value={k.signups_period} note={`${k.signups_today} today · ${k.logins_today} logged in today`} />
            <Tile label="Students" value={k.students_total.toLocaleString("en-IN")} href="/admin/people" note="all accounts" />
            <Tile label="Customers" value={k.customers_total} href="/admin/people?show=customers" note={`${k.active_packs} packs active now`} />
            <Tile label={`Revenue · ${days} days`} value={rupees(k.revenue_period_paise)} note={`${k.orders_period} sales · ${rupees(k.revenue_total_paise)} all time`} />
            <Tile label={`Tests · ${days} days`} value={k.tests_period} note={`${k.tests_finished_period} finished`} />
            <Tile label="Checkout not finished" value={k.unpaid_checkouts} href="/admin/people?show=checkout" alert={k.unpaid_checkouts > 0} note="best people to offer" />
            <Tile label="New messages" value={k.open_messages} href="/admin/messages" alert={k.open_messages > 0} />
            <Tile label="Open question reports" value={k.open_reports} href="/admin/reports" alert={k.open_reports > 0} />
          </section>

          <section className="card owner-card">
            <div className="owner-card-head">
              <h2>Day by day</h2>
              <div className="filters">
                {METRICS.map((x) => (
                  <button key={x.key} type="button" className={`chip${metric === x.key ? " active" : ""}`} onClick={() => setMetric(x.key)}>{x.label}</button>
                ))}
              </div>
            </div>
            <DailyBars label={m.label} data={data.daily.map((d) => ({ date: d.date, value: d[metric] as number }))}
                       format={m.money ? (n) => rupees(n) : undefined} />
          </section>

          <div className="owner-grid">
            <section className="card owner-card">
              <h2>From visit to sale</h2>
              <p className="muted small">People who signed up in the last {days} days, and how far they got.</p>
              {f && <BarList rows={[
                { label: "Visitors", value: f.visitors },
                { label: "Signed up", value: f.signed_up, note: `${f.signed_up} · ${pct(f.signed_up, f.visitors)}` },
                { label: "Took a test", value: f.took_a_test, note: `${f.took_a_test} · ${pct(f.took_a_test, f.signed_up)}` },
                { label: "Started to buy", value: f.started_checkout, note: `${f.started_checkout} · ${pct(f.started_checkout, f.signed_up)}` },
                { label: "Paid", value: f.paid, note: `${f.paid} · ${pct(f.paid, f.signed_up)}` },
              ]} />}
            </section>

            <section className="card owner-card">
              <h2>Follow up: best people to offer</h2>
              <p className="muted small">Not paying yet, ranked by interest. Send them a coupon (Admin → Sales) with a message.</p>
              {data.leads.length === 0 ? <p className="muted small">No one to follow up yet.</p> : (
                <ul className="lead-list">
                  {data.leads.slice(0, 8).map((p) => (
                    <li key={p.id}>
                      <div className="lead-top">
                        <Link href={`/admin/people/${p.id}`}><b>{p.name}</b></Link>
                        <span className="muted small">{p.primary_exam ?? ""} · active {ago(p.last_active)}</span>
                      </div>
                      <div className="small muted">{p.lead_reasons.join(" · ")}</div>
                      <FollowUp p={p} />
                    </li>
                  ))}
                </ul>
              )}
              <Link href="/admin/people?show=leads" className="small">See all leads →</Link>
            </section>

            <section className="card owner-card">
              <h2><span className="live-dot" aria-hidden /> Online now</h2>
              {data.online.length === 0 ? <p className="muted small">No one in the last 5 minutes.</p> : (
                <ul className="feed">
                  {data.online.map((o, i) => (
                    <li key={i}>
                      <span>{o.user_id ? <Link href={`/admin/people/${o.user_id}`}>{o.name}</Link> : "Visitor"}</span>
                      <span className="muted small"> on <code>{o.path}</code> · {DEVICE[o.device] ?? o.device}{o.country ? ` · ${o.country}` : ""} · {ago(o.at)}</span>
                    </li>
                  ))}
                </ul>
              )}
            </section>

            <section className="card owner-card">
              <h2>Latest activity</h2>
              {data.activity.length === 0 ? <p className="muted small">Nothing yet.</p> : (
                <ul className="feed">
                  {data.activity.slice(0, 20).map((a, i) => (
                    <li key={i}>
                      <span aria-hidden>{KIND_ICON[a.kind] ?? "•"}</span>{" "}
                      {a.user_id ? <Link href={`/admin/people/${a.user_id}`}>{a.text}</Link> : a.text}
                      <span className="muted small"> · {ago(a.at)}</span>
                    </li>
                  ))}
                </ul>
              )}
            </section>

            <section className="card owner-card">
              <h2>Sales by pack</h2>
              <BarList empty="No sales yet." rows={data.sales_by_pack.map((s) => ({
                label: s.pack, value: s.revenue_paise, note: `${rupees(s.revenue_paise)} · ${s.orders} sold` }))} />
            </section>

            <section className="card owner-card">
              <h2>Most taken tests · {days} days</h2>
              <BarList empty="No tests taken yet." rows={data.top_tests.map((t) => ({ label: t.title, value: t.attempts }))} />
            </section>

            <section className="card owner-card">
              <h2>Most visited pages</h2>
              <BarList rows={data.top_pages.map((p) => ({ label: <code>{p.path}</code>, value: p.views }))} />
            </section>

            <section className="card owner-card">
              <h2>Where visitors come from</h2>
              <BarList rows={data.sources.map((s) => ({ label: s.source, value: s.visitors }))} />
              <h3 className="small">Device</h3>
              <BarList rows={data.devices.map((d) => ({ label: DEVICE[d.device] ?? d.device, value: d.visitors }))} />
              {data.countries.length > 0 && <>
                <h3 className="small">Country</h3>
                <BarList rows={data.countries.map((c) => ({ label: c.country, value: c.visitors }))} />
              </>}
            </section>

            <section className="card owner-card">
              <h2>Students by exam</h2>
              <BarList rows={data.exams.map((e) => ({ label: e.exam.replaceAll("_", " "), value: e.students }))} />
            </section>
          </div>

          <section className="card owner-card">
            <h2>Recent orders</h2>
            {data.recent_orders.length === 0 ? <p className="muted small">No orders yet.</p> : (
              <div className="table-wrap">
                <table className="table small">
                  <thead><tr><th>When</th><th>Student</th><th>Pack</th><th>Amount</th><th>Status</th></tr></thead>
                  <tbody>
                    {data.recent_orders.map((o, i) => (
                      <tr key={i}>
                        <td>{when(o.at)}</td>
                        <td><Link href={`/admin/people/${o.user_id}`}>{o.name ?? "—"}</Link></td>
                        <td>{o.pack}</td>
                        <td>{rupees(o.amount_paise)}{o.discount_paise ? <span className="muted"> (−{rupees(o.discount_paise)})</span> : null}</td>
                        <td>
                          <span className={`badge status-${o.status}`}>{o.status === "paid" ? "✓ Paid" : o.status === "created" ? "… Not paid" : o.status === "failed" ? "✕ Failed" : o.status}</span>
                          {o.provider === "fake" && <span className="muted"> (test payment)</span>}
                          {o.failure_reason && <div className="muted">{o.failure_reason}</div>}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </section>
        </>
      )}
    </>
  );
}
