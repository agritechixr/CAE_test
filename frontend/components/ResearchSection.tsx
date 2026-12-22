// Home page: "Research and development": six featured agriculture papers (one per topic), each with our note on
// why it matters and a reference link. "All research papers" opens the full list in a new tab.
import Icon from "@/components/Icon";
import { citation, linkLabel, topicStyle, type PublicPaper } from "@/lib/research";

export function PaperCard({ p }: { p: PublicPaper }) {
  const t = topicStyle(p.topic);
  return (
    <article className={`paper-card tone-${t.tone}`}>
      <div className="paper-top">
        <span className="paper-icon"><Icon name={t.icon} size={18} /></span>
        <span className="paper-topic">{t.short}</span>
        <span className="paper-year">{p.year}</span>
      </div>
      <h3 className="paper-title">
        <a href={p.url} target="_blank" rel="noopener noreferrer nofollow">{p.title}</a>
      </h3>
      {p.summary && <p className="paper-note">{p.summary}</p>}
      <p className="paper-cite small">{citation(p)}</p>
      <span className="news-ref small">Reference:{" "}
        <a href={p.url} target="_blank" rel="noopener noreferrer nofollow">{linkLabel(p.url)} ↗</a>
      </span>
    </article>
  );
}

export default function ResearchSection({ papers }: { papers: PublicPaper[] }) {
  if (papers.length === 0) return null;
  return (
    <section id="research" className="home-section research-section" aria-labelledby="research-title">
      <div className="news-feed-head">
        <h2 id="research-title"><Icon name="flask" size={22} className="accent" /> Research and development</h2>
        <span className="news-live">Agri intelligence</span>
      </div>
      <p className="muted research-lead">Papers that shape smart agriculture: farm machinery and robots, computer vision,
        vision-language AI, satellites, irrigation and soil and water conservation. Each with a short note on why it matters.</p>
      <div className="paper-grid">
        {papers.map((p) => <PaperCard key={p.id} p={p} />)}
      </div>
      <div className="news-more">
        <a className="button secondary" href="/research" target="_blank" rel="noopener">
          All research papers <Icon name="arrowRight" size={16} />
        </a>
      </div>
    </section>
  );
}
