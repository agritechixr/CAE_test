import type { Metadata } from "next";
import { initials, type TileItem, Tiles } from "@/components/ExamNav";
import { Progress } from "@/components/LastVisit";
import { FlowHead } from "@/components/PaperPages";
import { areasOf, chapterIn, loadPaper, paperPath, plural } from "@/lib/paperflow";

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
  const items: TileItem[] = areas.map((a) => {
    const chapters = new Set(a.tests.map((t) => chapterIn(a, t))).size;
    return { href: `${base}/chapter/${a.key}`, title: a.name, mark: initials(a.name),
             meta: `${plural(a.tests.length, "test")}${chapters > 1 ? ` · ${plural(chapters, "chapter")}` : ""}`,
             badge: a.tests.some((t) => t.is_free) ? "Free" : undefined };
  });
  const all = areas.flatMap((a) => a.tests);
  return (
    <>
      <FlowHead flow={flow} paper={paper} extra={[{ label: "Tests", href: `${base}` }, { label: "Chapter-wise tests" }]} />
      <div className="tiles-head"><h2>Chapter-wise tests</h2><span className="muted small">{plural(all.length, "test")} in {plural(areas.length, "broad topic")}</span></div>
      <Progress slugs={all.map((t) => t.slug)} />
      {items.length ? <Tiles items={items} /> : <p className="muted">None yet for this paper.</p>}
    </>
  );
}
