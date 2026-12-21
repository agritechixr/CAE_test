import type { Metadata } from "next";
import { notFound } from "next/navigation";
import ExamHead from "@/components/ExamHead";
import ExamTests from "@/components/ExamTests";
import { loadExam } from "@/lib/examinfo";
import { examYear, SITE_URL } from "@/lib/site";

export const dynamic = "force-dynamic";

export async function generateMetadata({ params }: { params: Promise<{ code: string }> }): Promise<Metadata> {
  const data = await loadExam((await params).code);
  if (!data) return { title: "Mock tests" };
  const { exam: e, tests } = data;
  const n = (kinds: string[]) => tests.filter((t) => kinds.includes(t.kind)).length;
  const full = n(["full_length"]), chapter = n(["topic_wise", "subject_wise"]), pyq = n(["previous_year"]);
  const parts = [full && `${full} full-length mocks`, chapter && `${chapter} chapter-wise tests`, pyq && `${pyq} previous-year papers`]
    .filter(Boolean).join(", ");
  return { title: `${e.short_name} mock tests ${examYear()}: online test series with solutions`,
           description: `${e.name}: ${parts || "online tests"} in the real exam pattern and time, with solutions, rank and `
             + "percentile, and your weak chapters after each test. Start with a free test.",
           alternates: { canonical: `${SITE_URL}/mock-tests/${e.code}` } };
}

/** One exam's tests on their own page: pack box, previous-year papers, full-length mocks, chapter tests by area. */
export default async function ExamMockTestsPage({ params }: { params: Promise<{ code: string }> }) {
  const { code } = await params;
  const data = await loadExam(code);
  if (!data) notFound();
  const { exam, tests } = data;
  return (
    <>
      <ExamHead exam={exam} section="mock-tests" backLabel="All exams" />
      {tests.length === 0 ? <p className="muted">Tests for {exam.short_name} are being prepared.</p>
        : <ExamTests tests={tests} names={[exam.name, exam.short_name]} />}
    </>
  );
}
