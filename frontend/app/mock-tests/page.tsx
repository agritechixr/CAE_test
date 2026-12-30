import type { Metadata } from "next";
import { redirect } from "next/navigation";
import Link from "next/link";
import ExamCards, { type ExamCardItem } from "@/components/ExamCards";
import Icon from "@/components/Icon";
import { ContinueChip } from "@/components/LastVisit";
import DailyMockCard from "@/components/DailyMockCard";
import { loadExams, pickExam } from "@/lib/examinfo";

export const dynamic = "force-dynamic";
export const metadata: Metadata = {
  title: "Agricultural Engineering mock tests for every exam",
  description: "Mock tests for GATE AG, ICAR PG, ICAR T-3/T-4, CWC, BPSC AE, UPPSC AE, RPSC AAE, UPSSSC JE, MPESB Sub Engineer, NSC Diploma Trainee and OICL AO Agriculture: previous-year papers, full-length mocks and chapter-wise tests, with rank and percentile.",
};

/** Mock tests menu entry, step 1: choose the exam (then its paper on /mock-tests/CODE). */
export default async function MockTestsPage({ searchParams }: { searchParams: Promise<{ exam?: string }> }) {
  const data = await loadExams();
  const asked = data ? pickExam(data.exams, (await searchParams).exam) : null;
  if (asked) redirect(`/mock-tests/${asked}`);

  const items: ExamCardItem[] = (data?.exams ?? []).map((e) => {
    const mine = data!.tests.filter((t) => t.exam_code === e.code);
    const n = (kinds: string[]) => mine.filter((t) => kinds.includes(t.kind)).length;
    return {
      code: e.code, category: e.category, short: e.short_name, name: e.name,
      chips: [[n(["previous_year"]), "PYQ"], [n(["full_length"]), "Full mocks"], [n(["topic_wise", "subject_wise"]), "Chapter"]],
      empty: mine.length === 0,
      packSlug: mine.flatMap((t) => t.unlock_with).find((p) => !p.is_free)?.slug ?? null,
    };
  });
  return (
    <>
      <div className="list-head">
        <h1><Icon name="file" size={28} className="accent" /> Mock tests</h1>
        <p className="muted">Choose your exam, then your paper: previous-year papers, full-length mocks and chapter-wise tests.{" "}
          <Link href="/syllabus">Looking for the syllabus? →</Link></p>
      </div>
      <ContinueChip />
      <DailyMockCard />
      {!data ? <div className="notice">Tests could not be loaded just now. Please refresh the page in a minute.</div>
        : <ExamCards items={items} base="/mock-tests" action="View tests" />}
    </>
  );
}
