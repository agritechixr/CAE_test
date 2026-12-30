import type { Metadata } from "next";
import { loadExam } from "@/lib/examinfo";
import { SectionExam } from "@/lib/sectionpage";
import { examYear } from "@/lib/site";

export const dynamic = "force-dynamic";

export async function generateMetadata({ params }: { params: Promise<{ code: string }> }): Promise<Metadata> {
  const data = await loadExam((await params).code, false);
  if (!data) return { title: "Exam not found" };
  return { title: `${data.exam.short_name} mock test ${examYear()}: full mocks, previous-year papers and chapter tests`,
           description: `${data.exam.name}: previous-year papers, full-length mock tests and chapter-wise tests for each paper, with rank and percentile.` };
}

/** Mock tests menu entry, step 2: the exam's papers, each opening its tests. */
export default async function MockTestsExam({ params, searchParams }: { params: Promise<{ code: string }>; searchParams: Promise<{ g?: string }> }) {
  return <SectionExam code={(await params).code} g={(await searchParams).g} section="tests" />;
}
