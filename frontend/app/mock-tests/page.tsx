import type { Metadata } from "next";
import { redirect } from "next/navigation";
import ExamCards, { type ExamCardItem } from "@/components/ExamCards";
import Icon from "@/components/Icon";
import { loadExams, pickExam } from "@/lib/examinfo";

export const dynamic = "force-dynamic";
export const metadata: Metadata = { title: "Mock tests", description: "Full-length mock tests and chapter-wise tests for GATE AG, ICAR PG, BPSC AE, UPPSC AE, RPSC AAE, CWC and ICAR T-3/T-4, with rank and percentile." };

/** One card per exam; a card opens that exam's own page (/mock-tests/GATE_AG) with all its tests. */
export default async function MockTestsPage({ searchParams }: { searchParams: Promise<{ exam?: string }> }) {
  const data = await loadExams();
  const asked = data ? pickExam(data.exams, (await searchParams).exam) : null;
  if (asked) redirect(`/mock-tests/${asked}`); // old links (?exam=GATE_AG) go to the exam's page

  const items: ExamCardItem[] = (data?.exams ?? []).map((e) => {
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
    };
  });

  return (
    <>
      <div className="list-head">
        <h1><Icon name="file" size={28} className="accent" /> Mock tests</h1>
        <p className="muted">
          Previous-year papers, full-length mocks in the real exam pattern and time, and chapter-wise tests grouped by
          area (farm machinery, irrigation, soil and water conservation, renewable energy, ... and General Studies).
          Choose your exam.
        </p>
      </div>
      {!data ? (
        <div className="notice">Tests could not be loaded just now. Please refresh the page in a minute.</div>
      ) : (
        <ExamCards items={items} base="/mock-tests" />
      )}
    </>
  );
}
