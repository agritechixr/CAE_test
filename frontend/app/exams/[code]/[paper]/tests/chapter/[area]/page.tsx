import type { Metadata } from "next";
import { notFound, redirect } from "next/navigation";
import ChapterCard from "@/components/ChapterCard";
import { initials, PrevNext } from "@/components/ExamNav";
import GoTo from "@/components/GoTo";
import { Progress } from "@/components/LastVisit";
import { FlowHead, FlowLinks } from "@/components/PaperPages";
import { areasOf, chapterIn, chapterTrail, loadPaper, paperMark, paperPath, plural, shortPaper } from "@/lib/paperflow";
import { groupBy } from "@/lib/testnames";

export const dynamic = "force-dynamic";

export async function generateMetadata({ params }: { params: Promise<{ code: string; paper: string; area: string }> }): Promise<Metadata> {
  const { code, paper, area } = await params;
  const { flow, paper: p, tests } = await loadPaper(code, paper);
  const a = areasOf(p, tests).find((x) => x.key === area);
  return { title: a ? `${a.name}: ${flow.exam.short_name} chapter-wise tests` : "Chapter tests" };
}

/** One broad topic's tests, one card for each chapter, with the previous and next topic. */
export default async function AreaPage({ params }: { params: Promise<{ code: string; paper: string; area: string }> }) {
  const { code, paper: key, area } = await params;
  const { flow, paper, tests } = await loadPaper(code, key);
  const areas = areasOf(paper, tests);
  if (area === "x") redirect(`${paperPath(flow.exam.code, paper.key)}/tests/chapter`); // the old address of every Hindi topic
  const i = areas.findIndex((a) => a.key === area);
  if (i < 0) notFound();
  const a = areas[i];
  const base = `${paperPath(flow.exam.code, paper.key)}/tests`;
  const names = [...(a.other ? [`${flow.exam.short_name} ${a.name}`] : []), flow.exam.name, flow.exam.short_name, ...(paper.head ? [`${paper.head.name.split(" (")[0]} ${paper.name}`] : [])];
  const at = (x?: (typeof areas)[number]) => x && { href: `${base}/chapter/${x.key}`, label: x.name };
  const chapters = groupBy(a.tests, (t) => chapterIn(a, t));
  return (
    <>
      <FlowHead flow={flow} crumbs={chapterTrail(flow, paper, a.name)} />
      <div className={`sub-head tone-${i % 6}`}>
        <span className="tile-mark" aria-hidden>{a.subject ? paperMark(shortPaper(a.name)) : initials(a.name)}</span>
        <div>
          <h2>{shortPaper(a.name)}</h2>
          <span className="muted small">{plural(a.tests.length, "test")}{chapters.length > 1 && ` · ${plural(chapters.length, "chapter")}`}</span>
        </div>
      </div>
      <GoTo picks={[
        { label: "Topic", current: `${base}/chapter/${a.key}`, options: areas.map((x) => ({ href: `${base}/chapter/${x.key}`, label: shortPaper(x.name) })) },
        { label: "Chapter", options: chapters.length > 3 ? chapters.map(([c], n) => ({ href: `#chapter-${n + 1}`, label: c })) : [] },
      ]} />
      <Progress slugs={a.tests.map((t) => t.slug)} />
      <div className="chapter-cards">
        {chapters.map(([chapter, rows], n) => (
          <div key={chapter} id={`chapter-${n + 1}`}><ChapterCard title={chapter} tests={rows} names={names} /></div>
        ))}
      </div>
      {!a.other && <FlowLinks links={[{ href: `${paperPath(flow.exam.code, paper.key)}/syllabus`, label: "This topic in the syllabus" }]} />}
      <PrevNext prev={at(areas[i - 1])} next={at(areas[i + 1])} />
    </>
  );
}
