import type { Metadata } from "next";
import { notFound } from "next/navigation";
import ExamHead from "@/components/ExamHead";
import ExamPapers from "@/components/ExamPapers";
import PackBox from "@/components/PackBox";
import { loadExam } from "@/lib/examinfo";

export const dynamic = "force-dynamic";

export async function generateMetadata({ params }: { params: Promise<{ code: string }> }): Promise<Metadata> {
  const data = await loadExam((await params).code, false);
  return data ? { title: `${data.exam.short_name} previous-year papers`,
                  description: `Previous-year question papers of ${data.exam.name} as online tests, with answers and solutions.` }
              : { title: "Previous-year papers" };
}

/** One exam's previous-year papers on their own page. */
export default async function ExamPapersPage({ params }: { params: Promise<{ code: string }> }) {
  const { code } = await params;
  const data = await loadExam(code);
  if (!data) notFound();
  const { exam, tests } = data;
  const pack = tests.flatMap((t) => t.unlock_with).find((p) => !p.is_free);
  return (
    <>
      <ExamHead exam={exam} section="papers" backLabel="All exams" />
      {pack && <PackBox slug={pack.slug} counts="" />}
      <ExamPapers code={exam.code} short={exam.short_name} tests={tests} />
    </>
  );
}
