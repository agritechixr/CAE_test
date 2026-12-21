import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import ExamHead from "@/components/ExamHead";
import SyllabusBody, { matchSubjects } from "@/components/SyllabusBody";
import { loadExam } from "@/lib/examinfo";

export const dynamic = "force-dynamic";

export async function generateMetadata({ params }: { params: Promise<{ code: string }> }): Promise<Metadata> {
  const data = await loadExam((await params).code, false);
  return data ? { title: `${data.exam.short_name} syllabus`,
                  description: `Syllabus and exam pattern of ${data.exam.name}, subject by subject.` }
              : { title: "Syllabus" };
}

/** One exam's pattern and syllabus on its own page. */
export default async function ExamSyllabusPage({ params }: { params: Promise<{ code: string }> }) {
  const { code } = await params;
  const data = await loadExam(code, false);
  if (!data) notFound();
  const { exam } = data;
  return (
    <>
      <ExamHead exam={exam} section="syllabus" backLabel="All exams" />
      {exam.subjects.length === 0 ? <p className="muted">The syllabus of {exam.short_name} is being added.</p>
        : <SyllabusBody exam={exam} subjects={matchSubjects(exam, "")} />}
      <p className="exam-drop-links"><Link href={`/exams/${exam.code}`}>Full syllabus, pattern and official PDF →</Link></p>
    </>
  );
}
