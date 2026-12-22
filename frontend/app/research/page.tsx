import type { Metadata } from "next";
import Link from "next/link";
import Icon from "@/components/Icon";
import { PaperCard } from "@/components/ResearchSection";
import { API_URL } from "@/lib/api";
import { TOPIC_STYLE, type ResearchPage } from "@/lib/research";

export const dynamic = "force-dynamic";
export const metadata: Metadata = {
  title: "Agriculture research papers",
  description: "Key research papers for smart agriculture: farm machinery and robotics, computer vision, vision-language AI models, satellite remote sensing, irrigation and soil and water conservation, with short notes on why each matters.",
};

async function load(topic?: string): Promise<ResearchPage> {
  const q = topic && TOPIC_STYLE[topic] ? `?topic=${encodeURIComponent(topic)}` : "";
  const res = await fetch(`${API_URL}/api/v1/research${q}`, { cache: "no-store" }).catch(() => null);
  return res?.ok ? res.json() : { topics: [], items: [] };
}

export default async function ResearchPapersPage({ searchParams }: { searchParams: Promise<{ topic?: string }> }) {
  const topic = (await searchParams).topic;
  const data = await load(topic);
  const total = data.topics.reduce((n, t) => n + t.count, 0);
  return (
    <>
      <div className="list-head">
        <h1><Icon name="flask" size={28} className="accent" /> Research and development</h1>
        <p className="muted">Research papers behind agricultural intelligence: farm machinery and robots, computer vision,
          vision-language models, satellite remote sensing, irrigation and soil and water conservation. Each paper has a
          short note on why it matters and a link to the paper. New papers are added as they come out.</p>
      </div>
      <nav className="notice-filter" aria-label="Topic">
        <Link href="/research" className={!topic ? "active" : undefined}>All <span className="muted small">({total})</span></Link>
        {data.topics.map((t) => (
          <Link key={t.topic} href={`/research?topic=${encodeURIComponent(t.topic)}`} className={topic === t.topic ? "active" : undefined}>
            {TOPIC_STYLE[t.topic]?.short ?? t.topic} <span className="muted small">({t.count})</span>
          </Link>
        ))}
      </nav>
      {data.items.length === 0 ? <p className="muted">No papers here yet.</p> : (
        <div className="paper-grid">{data.items.map((p) => <PaperCard key={p.id} p={p} />)}</div>
      )}
    </>
  );
}
