// One agriculture research paper as a card (the Research page), with our note and a reference link.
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
