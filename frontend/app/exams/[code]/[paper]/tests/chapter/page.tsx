import type { Metadata } from "next";
import GoTo from "@/components/GoTo";
import { Progress } from "@/components/LastVisit";
import { AreaTiles, FlowHead } from "@/components/PaperPages";
import { areasOf, chapterTrail, loadPaper, paperPath, plural } from "@/lib/paperflow";

export const dynamic = "force-dynamic";

export async function generateMetadata({ params }: { params: Promise<{ code: string; paper: string }> }): Promise<Metadata> {
  const { code, paper } = await params;
  const { flow } = await loadPaper(code, paper);
  return { title: `${flow.exam.short_name} chapter-wise tests by topic` };
}

/** Chapter-wise tests: a tile for each broad topic of the paper's syllabus. */
export default async function Chapters({ params }: { params: Promise<{ code: string; paper: string }> }) {
  const { code, paper: key } = await params;
  const { flow, paper, tests } = await loadPaper(code, key);
  const base = `${paperPath(flow.exam.code, paper.key)}/tests`;
  const areas = areasOf(paper, tests);
  const all = areas.flatMap((a) => a.tests);
  return (
    <>
      <FlowHead flow={flow} crumbs={chapterTrail(flow, paper)} />
      <div className="tiles-head"><h2>Chapter-wise tests</h2><span className="muted small">{plural(all.length, "test")} in {plural(areas.length, "broad topic")}</span></div>
      {areas.length > 6 && <GoTo picks={[{ label: "Topic", options: areas.map((a) => ({ href: `${base}/chapter/${a.key}`, label: a.name })) }]} />}
      <Progress slugs={all.map((t) => t.slug)} />
      {areas.length ? <AreaTiles flow={flow} paper={paper} /> : <p className="muted">None yet for this paper.</p>}
    </>
  );
}
