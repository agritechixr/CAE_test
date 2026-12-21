import type { Metadata } from "next";
import Link from "next/link";
import ExamCards, { type ExamCardItem } from "@/components/ExamCards";
import Icon from "@/components/Icon";
import ExamTests from "@/components/ExamTests";
import { loadExams, pickExam } from "@/lib/examinfo";

export const dynamic = "force-dynamic";
export const metadata: Metadata = { title: "Mock tests", description: "Full-length mock tests and chapter-wise tests for GATE AG, ICAR PG, BPSC AE, UPPSC AE, RPSC AAE, CWC and ICAR T-3/T-4, with rank and percentile." };

/** Every test of an exam: one row per exam; open it to see its previous-year papers, full-length mocks
 * and chapter-wise tests (grouped by area: farm machinery, irrigation, ..., and GS). */
export default async function MockTestsPage({ searchParams }: { searchParams: Promise<{ exam?: string }> }) {
  const data = await loadExams();
  const open = data ? pickExam(data.exams, (await searchParams).exam) : null;

  const items: ExamCardItem[] = (data?.exams ?? []).map((e) => {
    const names = [e.name, e.short_name];
    const mine = data!.tests.filter((t) => t.exam_code === e.code);
    const n = (kinds: string[]) => mine.filter((t) => kinds.includes(t.kind)).length;
    return {
      code: e.code,
      category: e.category,
      short: e.short_name,
      name: e.name,
      chips: [[n(["previous_year"]), "PYQ"], [n(["full_length"]), "Full mocks"], [n(["topic_wise", "subject_wise"]), "Chapter"]],
      empty: mine.length === 0,
      packSlug: mine.flatMap((t) => t.unlock_with).find((p) => !p.is_free)?.slug ?? null,
      // Only the open exam's tests are sent with the page; the others load when their card is opened.
      body: e.code !== open ? null : (
        <>
          {mine.length === 0 && <p className="muted">Tests for {e.short_name} are being prepared.</p>}
          <ExamTests tests={mine} names={names} />
          <div className="exam-drop-links">
            <Link href={`/syllabus?exam=${e.code}`}>Syllabus →</Link>
            <Link href={`/exams/${e.code}`}>Exam pattern →</Link>
          </div>
        </>
      ),
    };
  });

  return (
    <>
      <div className="list-head">
        <h1><Icon name="file" size={28} className="accent" /> Mock tests</h1>
        <p className="muted">
          Previous-year papers, full-length mocks in the real exam pattern and time, and chapter-wise tests grouped by
          area (farm machinery, irrigation, soil and water conservation, renewable energy, ... and General Studies).
          Click an exam to see its tests.
        </p>
      </div>
      {!data ? (
        <div className="notice">Tests could not be loaded just now. Please refresh the page in a minute.</div>
      ) : (
        <ExamCards items={items} open={open} />
      )}
    </>
  );
}
