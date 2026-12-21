import type { Metadata } from "next";
import { notFound } from "next/navigation";
import ExamHead from "@/components/ExamHead";
import ExamPapers from "@/components/ExamPapers";
import PackBox from "@/components/PackBox";
import { loadExam } from "@/lib/examinfo";
import { SITE_URL } from "@/lib/site";

export const dynamic = "force-dynamic";

export async function generateMetadata({ params }: { params: Promise<{ code: string }> }): Promise<Metadata> {
  const data = await loadExam((await params).code);
  if (!data) return { title: "Previous-year papers" };
  const { exam: e, tests } = data;
  const years = tests.filter((t) => t.kind === "previous_year" && t.pyq_year).map((t) => t.pyq_year!);
  const [lo, hi] = [Math.min(...years), Math.max(...years)];
  const span = years.length ? ` (${lo === hi ? lo : `${lo}–${hi}`})` : "";
  return { title: `${e.short_name} previous year question papers${span} with solutions`,
           description: `Solve ${years.length || ""} previous-year papers of ${e.name}${span} online, in exam time, `
             + "with answers, explanations and your rank.",
           alternates: { canonical: `${SITE_URL}/papers/${e.code}` } };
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
