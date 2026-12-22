import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import ExamHead from "@/components/ExamHead";
import SyllabusBody from "@/components/SyllabusBody";
import SyllabusTiles from "@/components/SyllabusTiles";
import { loadExam } from "@/lib/examinfo";
import { examYear, SITE_URL } from "@/lib/site";

export const dynamic = "force-dynamic";

export async function generateMetadata({ params }: { params: Promise<{ code: string }> }): Promise<Metadata> {
  const data = await loadExam((await params).code, false);
  if (!data) return { title: "Syllabus" };
  const e = data.exam;
  return { title: `${e.short_name} syllabus ${examYear()}: chapter-wise topics and exam pattern`,
           description: `${e.name} syllabus, subject by subject and chapter by chapter (${e.subjects.map((s) => s.name).slice(0, 4).join(", ")}`
             + `${e.subjects.length > 4 ? " and more" : ""}), with the exam pattern and marking. Practise each chapter with a test.`,
           alternates: { canonical: `${SITE_URL}/syllabus/${e.code}` } };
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
        : <>
            <div className="tiles-head"><h2>Exam pattern</h2>
              <Link className="small" href={`/exams/${exam.code}`}>Full pattern and official PDF →</Link></div>
            <SyllabusBody exam={exam} subjects={[]} />
            <div className="tiles-head"><h2>Syllabus</h2></div>
            <SyllabusTiles exam={exam} />
          </>}
    </>
  );
}
