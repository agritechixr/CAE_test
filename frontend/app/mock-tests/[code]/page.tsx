import type { Metadata } from "next";
import { notFound } from "next/navigation";
import ExamHead from "@/components/ExamHead";
import { Tiles } from "@/components/ExamNav";
import { kindTiles, splitTests } from "@/components/ExamTestPages";
import { testCounts } from "@/components/ExamTests";
import PackBox from "@/components/PackBox";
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

/** One exam's tests: the pack box, then a tile for each kind (PYQ, full mocks, chapter tests), each on its own page. */
export default async function ExamMockTestsPage({ params }: { params: Promise<{ code: string }> }) {
  const { code } = await params;
  const data = await loadExam(code);
  if (!data) notFound();
  const { exam, tests } = data;
  // The pack that unlocks this exam's tests: its price is shown once, above the tiles.
  const pack = tests.flatMap((t) => t.unlock_with).find((p) => !p.is_free);
  return (
    <>
      <ExamHead exam={exam} section="mock-tests" backLabel="All exams" />
      {tests.length === 0 ? <p className="muted">Tests for {exam.short_name} are being prepared.</p> : (
        <>
          {pack && <PackBox slug={pack.slug} counts={testCounts(tests)} />}
          <Tiles big items={kindTiles(exam.code, splitTests(tests))} />
        </>
      )}
    </>
  );
}
