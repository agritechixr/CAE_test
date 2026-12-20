import type { Metadata } from "next";
import Link from "next/link";
import ExamDropList, { type DropItem } from "@/components/ExamDropList";
import Icon from "@/components/Icon";
import ExamTests, { testCounts } from "@/components/ExamTests";
import { loadExams, pickExam } from "@/lib/examinfo";

export const dynamic = "force-dynamic";
export const metadata: Metadata = { title: "Mock tests", description: "Full-length mock tests and chapter-wise tests for GATE AG, ICAR PG, BPSC AE, UPPSC AE, RPSC AAE, CWC and ICAR T-3/T-4, with rank and percentile." };

/** Every test of an exam: one row per exam; open it to see its previous-year papers, full-length mocks
 * and chapter-wise tests (grouped by area: farm machinery, irrigation, ..., and GS). */
export default async function MockTestsPage({ searchParams }: { searchParams: Promise<{ exam?: string }> }) {
  const data = await loadExams();
  const open = data ? pickExam(data.exams, (await searchParams).exam) : null;

  const items: DropItem[] = (data?.exams ?? []).map((e) => {
    const names = [e.name, e.short_name];
    const mine = data!.tests.filter((t) => t.exam_code === e.code);
    const counts = testCounts(mine);
    return {
      code: e.code,
      category: e.category,
      empty: mine.length === 0,
      summary: (
        <>
          <span className="exam-drop-name"><b>{e.short_name}</b><span className="muted small">{e.name}</span></span>
          <span className={`exam-drop-count${mine.length ? "" : " none"}`}>{counts || "Coming soon"}</span>
        </>
      ),
      body: (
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
        <ExamDropList items={items} open={open} />
      )}
    </>
  );
}
