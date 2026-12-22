import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { initials, PrevNext } from "@/components/ExamNav";
import { numbered } from "@/components/ExamTests";
import { Progress } from "@/components/LastVisit";
import { FlowHead, FlowLinks } from "@/components/PaperPages";
import { TestRow } from "@/components/PublicTests";
import { areasOf, chapterIn, loadPaper, paperPath, plural } from "@/lib/paperflow";
import { groupBy, natural, shortTitle } from "@/lib/testnames";

export const dynamic = "force-dynamic";

export async function generateMetadata({ params }: { params: Promise<{ code: string; paper: string; area: string }> }): Promise<Metadata> {
  const { code, paper, area } = await params;
  const { flow, paper: p, tests } = await loadPaper(code, paper);
  const a = areasOf(p, tests).find((x) => x.key === area);
  return { title: a ? `${a.name}: ${flow.exam.short_name} chapter-wise tests` : "Chapter tests" };
}

/** One broad topic's tests, chapter by chapter, with the previous and next topic. */
export default async function AreaPage({ params }: { params: Promise<{ code: string; paper: string; area: string }> }) {
  const { code, paper: key, area } = await params;
  const { flow, paper, tests } = await loadPaper(code, key);
  const areas = areasOf(paper, tests);
  const i = areas.findIndex((a) => a.key === area);
  if (i < 0) notFound();
  const a = areas[i];
  const base = `${paperPath(flow.exam.code, paper.key)}/tests`;
  const names = [flow.exam.name, flow.exam.short_name, ...(paper.head ? [`${paper.head.name.split(" (")[0]} ${paper.name}`] : [])];
  const at = (x?: (typeof areas)[number]) => x && { href: `${base}/chapter/${x.key}`, label: x.name };
  const chapters = groupBy(a.tests, (t) => chapterIn(a, t));
  return (
    <>
      <FlowHead flow={flow} paper={paper} extra={[{ label: "Tests", href: base }, { label: "Chapter-wise", href: `${base}/chapter` }, { label: a.name }]} />
      <div className={`sub-head tone-${i % 6}`}>
        <span className="tile-mark" aria-hidden>{initials(a.name)}</span>
        <div>
          <h2>{a.name}</h2>
          <span className="muted small">{plural(a.tests.length, "test")}{chapters.length > 1 && ` · ${plural(chapters.length, "chapter")}`}</span>
        </div>
      </div>
      <Progress slugs={a.tests.map((t) => t.slug)} />
      <div className="area-body">
        {chapters.map(([chapter, rows]) => (
          <div key={chapter} className="chapter-block card">
            {chapters.length > 1 && <h4 className="chapter-head">{chapter} <span className="muted small">· {rows.length}</span></h4>}
            <ul className="paper-list inner">
              {numbered(rows.sort(natural).map((t) => [t, shortTitle(t.title, names)] as const))
                .map(([t, label]) => <TestRow key={t.slug} t={t} label={label} />)}
            </ul>
          </div>
        ))}
      </div>
      <FlowLinks links={[{ href: `${paperPath(flow.exam.code, paper.key)}/syllabus`, label: "This topic in the syllabus" }]} />
      <PrevNext prev={at(areas[i - 1])} next={at(areas[i + 1])} />
    </>
  );
}
