import Link from "next/link";
import IssueTools from "@/components/IssueTools";
import { issueDate, issuePath, KIND_NAME, KINDS, MAG_CSS, sourceName, type IssuePage } from "@/lib/magazine";
import type { PublicNews } from "@/lib/news";
import { SITE_URL } from "@/lib/site";

const Source = ({ n }: { n: PublicNews }) => (
  <small>Source: <a href={n.url} target="_blank" rel="noopener noreferrer nofollow">{sourceName(n)} ↗</a></small>
);

/** One daily, weekly or monthly issue: notes by subject first, then the headlines that have no note. */
export default function NewsIssue({ issue }: { issue: IssuePage }) {
  const { kind, items, others } = issue;
  const date = issueDate(kind, issue);
  const notes = items.filter((n) => n.summary);
  const brief = items.filter((n) => !n.summary);
  const subjects = [...new Set(notes.map((n) => n.category ?? "Other"))]
    .sort((a, b) => Number(a === "Other") - Number(b === "Other") || a.localeCompare(b));
  return (
    <>
      <div className="mag-tools">
        <nav className="notice-filter" aria-label="Issues">
          {KINDS.map((k) => <Link key={k} href={issuePath(k)} className={k === kind ? "active" : undefined}>{KIND_NAME[k]}</Link>)}
        </nav>
        <IssueTools title={`${KIND_NAME[kind]}, ${date}`} file={`agriculture-current-affairs-${kind}-${issue.first}.html`} />
      </div>
      <style dangerouslySetInnerHTML={{ __html: MAG_CSS }} />
      <div className="mag">
        <header className="mag-top">
          <p>Agriculture current affairs · {KIND_NAME[kind]}</p>
          <h1>{date}</h1>
          <p>{items.length} news {items.length === 1 ? "item" : "items"}, each with a link to its source</p>
        </header>
        <div className="mag-in">
          {subjects.map((s) => (
            <section key={s}>
              <h2>{s}</h2>
              {notes.filter((n) => (n.category ?? "Other") === s).map((n) => (
                <article key={n.id}><h3>{n.title}</h3><p>{n.summary}</p><Source n={n} /></article>
              ))}
            </section>
          ))}
          {brief.length > 0 && (
            <section>
              <h2>{notes.length ? "More headlines" : "Headlines"}</h2>
              <ul>{brief.map((n) => <li key={n.id}>{n.title}<br /><Source n={n} /></li>)}</ul>
            </section>
          )}
          <p className="mag-end">Practise for GATE, ICAR and State PCS Agricultural Engineering exams with a free quiz every
            day: <a href={`${SITE_URL}/daily-quiz`}>{SITE_URL.replace("https://", "")}/daily-quiz</a></p>
        </div>
      </div>
      {others.length > 0 && (
        <section className="mag-others">
          <h2>Other issues</h2>
          <nav className="notice-filter">
            {others.map((o) => <Link key={o.first} href={issuePath(kind, o)}>{issueDate(kind, o)} <span className="muted small">({o.count})</span></Link>)}
          </nav>
        </section>
      )}
    </>
  );
}
