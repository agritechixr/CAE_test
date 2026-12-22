import type { Metadata } from "next";
import { notFound } from "next/navigation";
import { initials, PrevNext } from "@/components/ExamNav";
import { AreaChapters, KindHead, loadExamTests } from "@/components/ExamTestPages";
import { loadExam } from "@/lib/examinfo";
import { chapterOf } from "@/lib/testgroups";

export const dynamic = "force-dynamic";

export async function generateMetadata({ params }: { params: Promise<{ code: string; area: string }> }): Promise<Metadata> {
  const { code } = await params;
  const data = await loadExam(code, false);
  return { title: data ? `${data.exam.short_name} chapter tests` : "Chapter tests" };
}

/** One area's chapter tests, chapter by chapter, with the previous and next area. */
export default async function AreaPage({ params, searchParams }: { params: Promise<{ code: string; area: string }>; searchParams: Promise<{ g?: string }> }) {
  const { code, area } = await params;
  const { exam, group, q, split, names } = await loadExamTests(code, (await searchParams).g);
  const i = split.areas.findIndex((a) => a.area.key === area);
  if (i < 0) notFound();
  const { area: a, tests } = split.areas[i];
  const at = (x?: (typeof split.areas)[number]) => x && { href: `/mock-tests/${exam.code}/chapter/${x.area.key}${q}`, label: x.area.label };
  const chapters = new Set(tests.map(chapterOf)).size;
  return (
    <>
      <KindHead exam={exam} label="Chapter-wise tests" group={group} more={[{ label: a.label.replace(/ \(.*\)$/, "") }]} />
      <div className={`sub-head tone-${i % 6}`}>
        <span className="tile-mark" aria-hidden>{initials(a.label)}</span>
        <div>
          <h2>{a.label}</h2>
          <span className="muted small">{tests.length} tests · {chapters} chapters</span>
        </div>
      </div>
      <AreaChapters tests={tests} names={names} />
      <PrevNext prev={at(split.areas[i - 1])} next={at(split.areas[i + 1])} />
    </>
  );
}
