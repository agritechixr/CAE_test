// Home page: the five newest agriculture news notes (approved by an admin; the reader runs every morning).
// "More news" opens the Current affairs page in a new tab.
import Icon from "@/components/Icon";
import { dayName, type PublicNews } from "@/lib/news";

const sourceLabel = (n: PublicNews) =>
  n.source === "manual" ? new URL(n.url).hostname.replace(/^www\./, "") : n.source_name.replace(/ \(.*\)$|, .*$/, "");

export default function NewsFeed({ items }: { items: PublicNews[] }) {
  return (
    <section id="news" className="home-section news-feed" aria-labelledby="news-feed-title">
      <div className="news-feed-head">
        <h2 id="news-feed-title"><Icon name="scroll" size={22} className="accent" /> Daily agriculture news</h2>
        <span className="news-live"><span className="news-dot" aria-hidden="true" /> Updated daily</span>
      </div>
      {items.length === 0 ? (
        <p className="card notice-empty muted">Agriculture news appears here every day: new varieties, schemes, reports
          and more.</p>
      ) : (
        <ul className="card news-list">
          {items.map((n) => (
            <li key={n.id}>
              <div className="news-meta small">
                <span className="news-date">{dayName(n.news_date)}</span>
                {n.category && <span className="notice-exam">{n.category}</span>}
              </div>
              <a className="news-title" href={n.url} target="_blank" rel="noopener noreferrer nofollow">{n.title}</a>
              {n.summary && <p className="news-summary">{n.summary}</p>}
              <span className="news-ref small">Reference:{" "}
                <a href={n.url} target="_blank" rel="noopener noreferrer nofollow">{sourceLabel(n)} ↗</a>
              </span>
            </li>
          ))}
        </ul>
      )}
      <div className="news-more">
        <a className="button secondary" href="/current-affairs" target="_blank" rel="noopener">
          More news <Icon name="arrowRight" size={16} />
        </a>
      </div>
    </section>
  );
}
