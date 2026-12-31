import type { Metadata } from "next";
import Link from "next/link";
import Icon from "@/components/Icon";
import MagazineCards from "@/components/MagazineCards";
import { API_URL } from "@/lib/api";
import { loadIssues, sourceName } from "@/lib/magazine";
import { dayName, monthName, type NewsMonthPage } from "@/lib/news";

export const dynamic = "force-dynamic";
export const metadata: Metadata = {
  title: "Agriculture current affairs",
  description: "Agriculture current affairs month by month: ICAR research and new varieties, government schemes and policy, reports and international news, in short notes for ICAR, BPSC, UPPSC, RPSC and other exams.",
};

async function load(month?: string): Promise<NewsMonthPage> {
  const q = month && /^20\d\d-(0[1-9]|1[0-2])$/.test(month) ? `?month=${month}` : "";
  const res = await fetch(`${API_URL}/api/v1/current-affairs${q}`, { cache: "no-store" }).catch(() => null);
  return res?.ok ? res.json() : { month: null, months: [], items: [] };
}

/** Approved agriculture news of one month, grouped by day. */
export default async function CurrentAffairsPage({ searchParams }: { searchParams: Promise<{ month?: string }> }) {
  const [data, issues] = await Promise.all([load((await searchParams).month), loadIssues()]);
  const days: [string, typeof data.items][] = [];
  for (const n of data.items) {
    const last = days[days.length - 1];
    if (last && last[0] === n.news_date) last[1].push(n); else days.push([n.news_date, [n]]);
  }
  return (
    <>
      <div className="list-head">
        <h1><Icon name="scroll" size={28} className="accent" /> Agriculture current affairs</h1>
        <p className="muted">Short notes on agriculture news: research and new varieties, schemes and policy, reports and
          international news. Useful for the General Knowledge and General Agriculture sections of ICAR, BPSC, UPPSC and RPSC
          exams. Each note links to the original article.</p>
      </div>
      <MagazineCards issues={issues} />
      {data.months.length > 0 && (
        <nav className="notice-filter" aria-label="Month">
          {data.months.map((m) => (
            <Link key={m.month} href={`/current-affairs?month=${m.month}`} className={data.month === m.month ? "active" : undefined}>
              {monthName(m.month)} <span className="muted small">({m.count})</span>
            </Link>
          ))}
        </nav>
      )}
      {data.items.length === 0 ? <p className="muted">No current affairs here yet. New notes are added every few days.</p> : (
        <>
          <h2>{data.month && monthName(data.month)}</h2>
          {days.map(([day, items]) => (
            <section key={day} className="card ca-day">
              <h3 className="ca-date">{dayName(day)}</h3>
              <ul className="ca-list">
                {items.map((n) => (
                  <li key={n.id}>
                    {n.category && <span className="notice-exam">{n.category}</span>}
                    <b>{n.title}</b>
                    {n.summary && <p>{n.summary}</p>}
                    <span className="news-ref small">Reference:{" "}
                      <a href={n.url} target="_blank" rel="noopener noreferrer nofollow">
                        {sourceName(n)} ↗
                      </a>
                    </span>
                  </li>
                ))}
              </ul>
            </section>
          ))}
        </>
      )}
    </>
  );
}
