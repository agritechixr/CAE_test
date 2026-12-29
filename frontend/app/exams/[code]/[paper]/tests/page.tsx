import { fullMockNote } from "@/lib/examnotes";
import type { Metadata } from "next";
import { redirect } from "next/navigation";
import { type TileItem, Tiles } from "@/components/ExamNav";
import { testCounts } from "@/components/ExamTests";
import { Progress } from "@/components/LastVisit";
import PackBox from "@/components/PackBox";
import { FlowHead, FlowLinks, PaperKeep } from "@/components/PaperPages";
import { areasOf, loadPaper, onlyPaper, paperPath, plural, sectionExamPath } from "@/lib/paperflow";

export const dynamic = "force-dynamic";

export async function generateMetadata({ params }: { params: Promise<{ code: string; paper: string }> }): Promise<Metadata> {
  const { code, paper } = await params;
  const { flow, paper: p } = await loadPaper(code, paper);
  const name = onlyPaper(flow) ? "" : ` ${p.head ? `${p.head.name} ${p.name}` : p.name}`;
  return { title: `${flow.exam.short_name}${name} mock tests: previous-year papers, full mocks and chapter tests` };
}

/** A paper's tests: previous-year papers, full mocks and chapter-wise tests, each on its own page. */
export default async function PaperTests({ params }: { params: Promise<{ code: string; paper: string }> }) {
  const { code, paper: key } = await params;
  const { flow, paper, tests } = await loadPaper(code, key);
  if (onlyPaper(flow)) redirect(sectionExamPath(flow.exam.code, "tests"));
  const base = `${paperPath(flow.exam.code, paper.key)}/tests`;
  const pyq = tests.filter((t) => t.kind === "previous_year");
  const full = tests.filter((t) => t.kind === "full_length");
  const areas = areasOf(paper, tests);
  const chapter = areas.reduce((n, a) => n + a.tests.length, 0);
  const years = pyq.map((t) => t.pyq_year).filter((y): y is number => !!y);
  const span = years.length ? (Math.min(...years) === Math.max(...years) ? `${years[0]}` : `${Math.min(...years)}–${Math.max(...years)}`) : "";
  const freeOf = (l: typeof tests) => (l.some((t) => t.is_free) ? "Free" : undefined);
  const items: TileItem[] = [];
  if (full.length) items.push({ href: `${base}/full`, art: "full", title: "Full mock tests",
    note: fullMockNote(flow.exam.code), meta: plural(full.length, "mock"), badge: freeOf(full) });
  if (chapter) items.push({ href: `${base}/chapter`, art: "chapter", title: "Chapter-wise tests",
    note: `One topic at a time, in ${plural(areas.length, "broad topic")}`, meta: plural(chapter, "test"),
    badge: freeOf(areas.flatMap((a) => a.tests)) });
  if (pyq.length) items.push({ href: `${base}/pyq`, art: "pyq", title: "Previous-year papers (PYQ)",
    note: `Real papers${span ? ` from ${span}` : ""}, newest first, with solutions`, meta: plural(pyq.length, "paper"), badge: freeOf(pyq) });
  const pack = tests.flatMap((t) => t.unlock_with).find((p) => !p.is_free);
  return (
    <>
      <FlowHead flow={flow} paper={paper} extra={[{ label: "Tests" }]} />
      <PaperKeep flow={flow} paper={paper} />
      {tests.length === 0 ? <p className="muted">Tests for this paper are being prepared.</p> : (
        <>
          {pack && <PackBox slug={pack.slug} counts={testCounts(tests)} />}
          <Progress slugs={tests.map((t) => t.slug)} />
          <Tiles big items={items} />
        </>
      )}
      <FlowLinks links={[{ href: `${paperPath(flow.exam.code, paper.key)}/syllabus`, label: "See the syllabus" },
                         { href: onlyPaper(flow) ? "/mock-tests" : sectionExamPath(flow.exam.code, "tests"), label: "Back" }]} />
    </>
  );
}
