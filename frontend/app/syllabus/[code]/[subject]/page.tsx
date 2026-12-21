import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import ExamHead from "@/components/ExamHead";
import { initials, PrevNext, slugify } from "@/components/ExamNav";
import { subjectPath } from "@/components/SyllabusTiles";
import { loadExam } from "@/lib/examinfo";
import { SITE_URL } from "@/lib/site";

export const dynamic = "force-dynamic";

async function load(code: string, subject: string) {
  const data = await loadExam(code, false);
  if (!data) return null;
  const list = data.exam.subjects;
  const i = list.findIndex((s) => slugify(s.name) === subject);
  return i < 0 ? null : { exam: data.exam, s: list[i], prev: list[i - 1], next: list[i + 1] };
}

export async function generateMetadata({ params }: { params: Promise<{ code: string; subject: string }> }): Promise<Metadata> {
  const { code, subject } = await params;
  const d = await load(code, subject);
  if (!d) return { title: "Syllabus" };
  return { title: `${d.s.name}: ${d.exam.short_name} syllabus, topic by topic`,
           description: `${d.exam.short_name} ${d.s.name} syllabus: ${d.s.topics.slice(0, 6).join(", ")}${d.s.topics.length > 6 ? " and more" : ""}.`,
           alternates: { canonical: `${SITE_URL}${subjectPath(d.exam.code, d.s.name)}` } };
}

/** One subject of an exam's syllabus: its topics, with the previous and next subject. */
export default async function SubjectPage({ params }: { params: Promise<{ code: string; subject: string }> }) {
  const { code, subject } = await params;
  const d = await load(code, subject);
  if (!d) notFound();
  const { exam, s, prev, next } = d;
  return (
    <>
      <ExamHead exam={exam} section="syllabus" backLabel="All exams"
                crumbs={[{ label: `${exam.short_name} syllabus`, href: `/syllabus/${exam.code}` }, { label: s.name }]} />
      <div className="sub-head tone-0">
        <span className="tile-mark" aria-hidden>{initials(s.name)}</span>
        <div>
          <h2>{s.name}</h2>
          <span className="muted small">{s.topics.length} topic{s.topics.length === 1 ? "" : "s"}
            {s.weightage != null && <> · about {s.weightage}% of the marks</>}{s.general && <> · general subject</>}</span>
        </div>
      </div>
      {s.topics.length > 0
        ? <ol className="topic-list">{s.topics.map((t) => <li key={t}>{t}</li>)}</ol>
        : <p className="muted">See the <Link href={`/exams/${exam.code}`}>full syllabus</Link> for this subject.</p>}
      <div className="sub-actions">
        <Link className="button" href={`/mock-tests/${exam.code}/chapter`}>Practise with chapter tests</Link>
        <Link className="button secondary" href={`/syllabus/${exam.code}`}>All {exam.short_name} subjects</Link>
      </div>
      <PrevNext prev={prev && { href: subjectPath(exam.code, prev.name), label: prev.name }}
                next={next && { href: subjectPath(exam.code, next.name), label: next.name }} />
    </>
  );
}
