"use client";

import { useMemo, useState } from "react";
import { BarList, Columns, DailyBars } from "@/components/OwnerCharts";
import { ago, type Journey, type JourneyEvent } from "@/lib/owner";

const METRICS = [
  { key: "pages", label: "Pages viewed" },
  { key: "minutes", label: "Minutes on site" },
  { key: "tests", label: "Tests started" },
] as const;

/** Timeline filters: which event kinds each shows. */
const FILTERS: { key: string; label: string; kinds: string[] | null }[] = [
  { key: "all", label: "Everything", kinds: null },
  { key: "tests", label: "Tests", kinds: ["test_view", "test_start", "test_taking", "test_finish", "result"] },
  { key: "money", label: "Packs & payments", kinds: ["pack", "checkout", "paid", "access"] },
  { key: "pages", label: "Pages", kinds: ["page", "exam", "pack"] },
  { key: "other", label: "Sign-up & messages", kinds: ["signup", "message"] },
];

const MARK: Record<string, string> = {
  page: "📄", exam: "📚", pack: "💰", test_view: "👀", test_start: "▶️", test_taking: "✍️", test_finish: "✅",
  result: "📊", checkout: "🛒", paid: "💳", access: "🔓", message: "✉️", signup: "🎉",
};
const WEEKDAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"];

const dayName = (iso: string) => new Date(iso).toLocaleDateString("en-IN", { weekday: "short", day: "numeric", month: "short", year: "numeric" });
const time = (iso: string) => new Date(iso).toLocaleTimeString("en-IN", { hour: "2-digit", minute: "2-digit" });
const mins = (m: number) => (m >= 60 ? `${Math.floor(m / 60)} h ${m % 60} min` : `${m} min`);

/** Everything one student did on the site: hints for an offer, activity charts, interests and a full timeline. */
export default function PersonJourney({ j }: { j: Journey }) {
  const [metric, setMetric] = useState<(typeof METRICS)[number]["key"]>("pages");
  const [filter, setFilter] = useState("all");
  const [limit, setLimit] = useState(150);
  const m = METRICS.find((x) => x.key === metric)!;
  const s = j.summary;

  const groups = useMemo(() => {
    const kinds = FILTERS.find((f) => f.key === filter)?.kinds;
    const shown = j.events.filter((e) => !kinds || kinds.includes(e.kind)).slice(0, limit);
    const out: { day: string; items: JourneyEvent[] }[] = [];
    for (const e of shown) {
      const d = dayName(e.at);
      if (out.length && out[out.length - 1].day === d) out[out.length - 1].items.push(e);
      else out.push({ day: d, items: [e] });
    }
    return { out, more: j.events.filter((e) => !kinds || kinds.includes(e.kind)).length > limit };
  }, [j.events, filter, limit]);

  const devices = Object.entries(j.devices).sort((a, b) => b[1] - a[1]);

  return (
    <>
      {j.hints.length > 0 && (
        <section className="card owner-card journey-hints">
          <h2>What to offer: what we know</h2>
          <ul>{j.hints.map((h) => <li key={h}>{h}</li>)}</ul>
        </section>
      )}

      <section className="owner-tiles">
        <div className="stat"><span>Visits</span><b>{s.visits}</b><small className="muted">{s.pages_per_visit} pages a visit</small></div>
        <div className="stat"><span>Time on site</span><b className="small-b">{mins(s.minutes_total)}</b><small className="muted">about {mins(s.minutes_avg)} a visit (estimate)</small></div>
        <div className="stat"><span>Pages viewed</span><b>{s.pages}</b><small className="muted">{s.pages_logged_out} while not logged in</small></div>
        <div className="stat"><span>First visit</span><b className="small-b">{s.first_visit ? dayName(s.first_visit) : "—"}</b><small className="muted">{s.first_source ? `came from ${s.first_source}` : "came directly"}</small></div>
        <div className="stat"><span>Last visit</span><b className="small-b">{ago(s.last_visit)}</b><small className="muted">{devices.map(([d, n]) => `${d} ${n}`).join(" · ") || "—"}</small></div>
      </section>

      <section className="card owner-card">
        <div className="owner-head">
          <h2>Last 30 days</h2>
          <div className="filters">
            {METRICS.map((x) => (
              <button key={x.key} type="button" className={`chip${metric === x.key ? " active" : ""}`} onClick={() => setMetric(x.key)}>{x.label}</button>
            ))}
          </div>
        </div>
        <DailyBars label={m.label} data={j.daily.map((d) => ({ date: d.date, value: d[metric] }))} />
      </section>

      <div className="owner-grid">
        <section className="card owner-card">
          <h2>When they are online (India time)</h2>
          <h3 className="small">Hour of the day</h3>
          <Columns label="Hour of the day" unit="pages" tickEvery={3}
                   data={j.hours.map((v, h) => ({ label: `${String(h).padStart(2, "0")}`, value: v }))} />
          <h3 className="small">Day of the week</h3>
          <Columns label="Day of the week" unit="pages" data={j.weekdays.map((v, i) => ({ label: WEEKDAYS[i], value: v }))} />
        </section>
        <section className="card owner-card">
          <h2>Interested in</h2>
          <h3 className="small">Exams (pages viewed)</h3>
          <BarList rows={j.interests.exams.map(([label, value]) => ({ label, value }))} empty="No exam pages yet." />
          <h3 className="small">Packs looked at</h3>
          <BarList rows={j.interests.packs.map(([label, value]) => ({ label, value }))} empty="Has not opened a pack page." />
          {j.interests.chapters.length > 0 && <>
            <h3 className="small">Chapters</h3>
            <BarList rows={j.interests.chapters.map(([label, value]) => ({ label, value }))} />
          </>}
          {j.interests.tests_opened_not_started.length > 0 && <>
            <h3 className="small">Tests opened but never started</h3>
            <BarList rows={j.interests.tests_opened_not_started.map(([label, value]) => ({ label, value }))} />
          </>}
        </section>
      </div>

      <section className="card owner-card">
        <div className="owner-head">
          <h2>Everything they did ({j.events_total})</h2>
          <div className="filters">
            {FILTERS.map((f) => (
              <button key={f.key} type="button" className={`chip${filter === f.key ? " active" : ""}`}
                      onClick={() => { setFilter(f.key); setLimit(150); }}>{f.label}</button>
            ))}
          </div>
        </div>
        {groups.out.length === 0 ? <p className="muted small">Nothing here yet.</p> : groups.out.map((g) => (
          <div key={g.day} className="journey-day">
            <h3 className="small">{g.day}</h3>
            <ul className="journey-list">
              {g.items.map((e, i) => (
                <li key={i} className={`journey-${e.kind}`}>
                  <span className="journey-time">{time(e.at)}</span>
                  <span className="journey-mark" aria-hidden="true">{MARK[e.kind] ?? "•"}</span>
                  <span className="journey-text">
                    {e.label}
                    {e.detail && <span className="muted"> · {e.detail}</span>}
                    {e.path && <span className="muted small"> · {e.device}{e.from ? ` · from ${e.from}` : ""}
                      {e.logged_in === false ? " · not logged in" : ""}</span>}
                  </span>
                </li>
              ))}
            </ul>
          </div>
        ))}
        {groups.more && <button type="button" className="button secondary small" onClick={() => setLimit((l) => l + 300)}>Show more</button>}
        {j.events_total > j.events.length && <p className="muted small">Showing the latest {j.events.length} of {j.events_total}.</p>}
      </section>

      {j.visits.length > 0 && (
        <details className="card owner-card">
          <summary>Visits one by one ({j.visits.length})</summary>
          <div className="table-wrap"><table className="table small">
            <thead><tr><th>Started</th><th>Pages</th><th>Time (estimate)</th></tr></thead>
            <tbody>{j.visits.map((v) => (
              <tr key={v.start}><td>{dayName(v.start)} {time(v.start)}</td><td>{v.pages}</td><td>{mins(v.minutes)}</td></tr>
            ))}</tbody>
          </table></div>
        </details>
      )}
    </>
  );
}
