import type { Metadata } from "next";
import { notFound } from "next/navigation";
import ExamHead from "@/components/ExamHead";
import ExamTests from "@/components/ExamTests";
import { loadExam } from "@/lib/examinfo";

export const dynamic = "force-dynamic";

export async function generateMetadata({ params }: { params: Promise<{ code: string }> }): Promise<Metadata> {
  const data = await loadExam((await params).code, false);
  return data ? { title: `${data.exam.short_name} mock tests`,
                  description: `Full-length mock tests, previous-year papers and chapter-wise tests for ${data.exam.name}.` }
              : { title: "Mock tests" };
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
