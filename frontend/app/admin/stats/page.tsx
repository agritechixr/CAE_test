"use client";

// Admin → Statistics: visits, where visitors come from, what they open, and how many sign up and take a test.
// Counts only (no names); admins, the owner and their browsers are left out.
import { useCallback, useEffect, useState } from "react";
import { BarList, Columns, DailyBars } from "@/components/OwnerCharts";
import { ApiError, call } from "@/lib/auth";

type Row = { label: string; value: number };
type Stats = {
  days: number;
  kpis: {
    visitors: number; prev_visitors: number; page_views: number; prev_page_views: number; new_visitors: number;
    returning_visitors: number; logged_in: number; signups: number; tests_started: number; tests_finished: number;
    pages_per_visitor: number; online_now: number; accounts: number;
  };
  daily: { date: string; visitors: number; page_views: number; new_visitors: number; logged_in: number; signups: number; tests: number }[];
  hours: number[]; weekdays: number[]; funnel: Row[]; sources: Row[]; campaigns: Row[]; sections: Row[]; exams: Row[];
  top_pages: (Row & { visitors: number })[]; landing: Row[]; devices: Row[]; countries: Row[];
};

const PERIODS = [7, 30, 90];
const METRICS = [
  { key: "visitors", label: "Visitors" }, { key: "page_views", label: "Pages opened" },
  { key: "new_visitors", label: "New visitors" }, { key: "logged_in", label: "Logged in" },
  { key: "signups", label: "Sign-ups" }, { key: "tests", label: "Tests started" },
] as const;
const WEEKDAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"];
const COUNTRY: Record<string, string> = { IN: "India", US: "United States", NP: "Nepal", BD: "Bangladesh", AE: "UAE" };
const hourLabel = (h: number) => (h === 0 ? "12a" : h < 12 ? `${h}a` : h === 12 ? "12p" : `${h - 12}p`);

function Tile({ label, value, note, change }: { label: string; value: React.ReactNode; note?: string; change?: number | null }) {
  return (
    <div className="stat owner-tile">
      <span>{label}</span>
      <b>{value}</b>
      {change != null && (
        <small className={change >= 0 ? "stat-up" : "stat-down"}>
          {change >= 0 ? "▲" : "▼"} {Math.abs(change)}% vs previous {""}period
        </small>
      )}
      {note && <small className="muted">{note}</small>}
    </div>
  );
}

const change = (now: number, before: number) => (before > 0 ? Math.round(((now - before) / before) * 100) : null);
const pct = (a: number, b: number) => (b ? `${Math.round((a / b) * 100)}%` : "—");

export default function StatsPage() {
  const [days, setDays] = useState(30);
  const [metric, setMetric] = useState<(typeof METRICS)[number]["key"]>("visitors");
  const [data, setData] = useState<Stats | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [updated, setUpdated] = useState<Date | null>(null);

  const load = useCallback(() => {
    call<Stats>(`/admin/stats?days=${days}`)
      .then((d) => { setData(d); setError(null); setUpdated(new Date()); })
      .catch((err) => setError(err instanceof ApiError ? err.message : "Could not load the statistics."));
  }, [days]);
  useEffect(() => {
    load();
    const t = setInterval(load, 120_000);
    return () => clearInterval(t);
  }, [load]);

  const k = data?.kpis;
  const m = METRICS.find((x) => x.key === metric)!;
  const visitors = k?.visitors ?? 0;
  const share = (rows: Row[]) => rows.map((r) => ({ label: r.label, value: r.value, note: `${r.value} · ${pct(r.value, visitors)}` }));

  return (
    <>
      <div className="owner-head">
        <h1>📈 Statistics</h1>
        <div className="filters">
          {PERIODS.map((p) => (
            <button key={p} type="button" className={`chip${days === p ? " active" : ""}`} onClick={() => setDays(p)}>Last {p} days</button>
          ))}
          <button type="button" className="chip" onClick={load}>↻ Refresh</button>
        </div>
      </div>
      <p className="muted small">
        {updated && <>Updated {updated.toLocaleTimeString("en-IN", { hour: "numeric", minute: "2-digit" })} · refreshes every 2 minutes · </>}
        A visitor is one browser or phone. Admins and the owner (and any browser they logged in on) are not counted.
      </p>
      {error && <p className="error">{error}</p>}
      {!data || !k ? <p className="muted">Loading…</p> : (
        <>
          <section className="owner-tiles">
            <Tile label="Online now" value={<><span className="live-dot" aria-hidden /> {k.online_now}</>} note="last 5 minutes" />
            <Tile label={`Visitors · ${days} days`} value={k.visitors.toLocaleString("en-IN")} change={change(k.visitors, k.prev_visitors)}
                  note={`${k.new_visitors} new · ${k.returning_visitors} came back`} />
            <Tile label="Pages opened" value={k.page_views.toLocaleString("en-IN")} change={change(k.page_views, k.prev_page_views)}
                  note={`${k.pages_per_visitor} pages per visitor`} />
            <Tile label="Logged-in students" value={k.logged_in} note="used the site while logged in" />
            <Tile label="New sign-ups" value={k.signups} note={`${k.accounts} student accounts in all`} />
            <Tile label="Tests started" value={k.tests_started} note={`${k.tests_finished} finished`} />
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
            <DailyBars label={m.label} data={data.daily.map((d) => ({ date: d.date, value: d[metric] }))} />
          </section>

          <div className="owner-grid">
            <section className="card owner-card">
              <h2>From visit to test</h2>
              <p className="muted small">How far visitors got in the last {days} days. The percentage is of all visitors.</p>
              <BarList rows={data.funnel.map((r) => ({ ...r, note: `${r.value} · ${pct(r.value, data.funnel[0].value)}` }))} />
            </section>
            <section className="card owner-card">
              <h2>Where visitors came from</h2>
              <p className="muted small">&quot;Direct / shared link&quot;: typed the address, a bookmark, or a link in WhatsApp or another app.</p>
              <BarList rows={share(data.sources)} />
              {data.campaigns.length > 0 && <>
                <h3>Telegram posts that brought visitors</h3>
                <BarList rows={data.campaigns} />
              </>}
            </section>
          </div>

          <div className="owner-grid">
            <section className="card owner-card">
              <h2>When people visit (India time)</h2>
              <Columns label="Hour of the day" unit="visitors" tickEvery={3}
                       data={data.hours.map((v, h) => ({ label: hourLabel(h), value: v }))} />
            </section>
            <section className="card owner-card">
              <h2>Visitors by day of the week</h2>
              <Columns label="Day of the week" unit="visits" data={data.weekdays.map((v, i) => ({ label: WEEKDAYS[i], value: v }))} />
            </section>
          </div>

          <div className="owner-grid">
            <section className="card owner-card">
              <h2>What visitors opened</h2>
              <p className="muted small">Visitors who opened each part of the site at least once.</p>
              <BarList rows={share(data.sections)} />
            </section>
            <section className="card owner-card">
              <h2>Which exam they looked at</h2>
              <BarList rows={share(data.exams)} empty="No exam pages opened yet." />
              <h3>First page they saw</h3>
              <BarList rows={data.landing} />
            </section>
          </div>

          <div className="owner-grid">
            <section className="card owner-card">
              <h2>Most opened pages</h2>
              <BarList rows={data.top_pages.map((r) => ({ label: <code className="small">{r.label}</code>, value: r.value, note: `${r.value} · ${r.visitors} visitors` }))} />
            </section>
            <section className="card owner-card">
              <h2>Phone or computer</h2>
              <BarList rows={share(data.devices)} />
              <h3>Country</h3>
              <BarList rows={share(data.countries.map((c) => ({ ...c, label: COUNTRY[c.label] ?? c.label })))} />
            </section>
          </div>
        </>
      )}
    </>
  );
}
