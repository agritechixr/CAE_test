import type { Metadata } from "next";
import Link from "next/link";
import ExamCards, { type ExamCardItem } from "@/components/ExamCards";
import Icon from "@/components/Icon";
import { loadExams } from "@/lib/examinfo";

export const dynamic = "force-dynamic";
export const metadata: Metadata = {
  title: "Try 10 questions free, no sign-up",
  description: "Try 10 real exam-pattern questions of GATE AG, ICAR PG, ICAR T-3/T-4, CWC, BPSC AE, UPPSC AE or RPSC AAE, with answers and solutions. No sign-up needed.",
};

/** Choose an exam, then try ten of its questions without an account. */
export default async function TryPage() {
  const data = await loadExams();
  const items: ExamCardItem[] = (data?.exams ?? [])
    .filter((e) => data!.tests.some((t) => t.exam_code === e.code && t.is_free))
    .map((e) => ({ code: e.code, category: e.category, short: e.short_name, name: e.name, chips: [[10, "questions"], ["No sign-up", ""]] }));
  return (
    <>
      <div className="list-head">
        <h1><Icon name="target" size={28} className="accent" /> Try 10 questions free</h1>
        <p className="muted">No account needed. Pick your exam, answer ten questions in the exam&apos;s style and see the
          answers with solutions. New questions every day. <Link href="/daily-quiz">Or take the daily quiz →</Link></p>
      </div>
      {!data ? <div className="notice">Exams could not be loaded just now. Please refresh the page in a minute.</div>
        : <ExamCards items={items} base="/try" action="Try 10 questions" showPrice={false} />}
    </>
  );
}
