import type { Metadata } from "next";
import { initials, PrevNext, type TileItem, Tiles } from "@/components/ExamNav";
import { KindHead, kindNeighbours, loadExamTests } from "@/components/ExamTestPages";
import { loadExam } from "@/lib/examinfo";
import { chapterOf } from "@/lib/testgroups";

export const dynamic = "force-dynamic";

export async function generateMetadata({ params }: { params: Promise<{ code: string }> }): Promise<Metadata> {
  const data = await loadExam((await params).code, false);
  return { title: data ? `${data.exam.short_name} chapter-wise tests` : "Chapter-wise tests" };
}

/** An exam's chapter tests: a tile for each area; each opens the area's chapters. */
export default async function ChapterAreas({ params, searchParams }: { params: Promise<{ code: string }>; searchParams: Promise<{ g?: string }> }) {
  const { exam, group, q, split } = await loadExamTests((await params).code, (await searchParams).g);
  const { prev, next } = kindNeighbours(exam.code, split, "chapter", q);
  const tile = ({ area, tests }: (typeof split.areas)[number]): TileItem => {
    const chapters = new Set(tests.map(chapterOf)).size;
    return { href: `/mock-tests/${exam.code}/chapter/${area.key}${q}`, title: area.label.replace(/ \(.*\)$/, ""),
             note: /\(.*\)$/.test(area.label) ? area.label.match(/\((.*)\)$/)![1] : undefined, mark: initials(area.label),
             meta: `${tests.length} test${tests.length === 1 ? "" : "s"} · ${chapters} chapter${chapters === 1 ? "" : "s"}`,
             badge: tests.some((t) => t.is_free) ? "Free" : undefined };
  };
  const core = split.areas.filter((a) => !a.area.gs);
  const gs = split.areas.filter((a) => a.area.gs);
  return (
    <>
      <KindHead exam={exam} label="Chapter-wise tests" group={group} />
      <div className="tiles-head"><h2>Chapter-wise tests</h2><span className="muted small">{split.chapter.length} tests</span></div>
      {core.length > 0 && gs.length > 0 && <div className="tiles-head"><h3>{group ? group.name : "Agricultural Engineering"}</h3></div>}
      {core.length > 0 && <Tiles items={core.map(tile)} />}
      {gs.length > 0 && <div className="tiles-head"><h3>General Studies, Hindi and English</h3></div>}
      {gs.length > 0 && <Tiles items={gs.map(tile)} />}
      {split.chapter.length === 0 && <p className="muted">None yet for {exam.short_name}.</p>}
      <PrevNext prev={prev} next={next} />
    </>
  );
}
