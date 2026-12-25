import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import Icon from "@/components/Icon";
import TryQuiz from "@/components/TryQuiz";
import { loadExam } from "@/lib/examinfo";

export const dynamic = "force-dynamic";

export async function generateMetadata({ params }: { params: Promise<{ code: string }> }): Promise<Metadata> {
  const data = await loadExam((await params).code, false);
  if (!data) return { title: "Exam not found" };
  return { title: `${data.exam.short_name}: try 10 questions free, no sign-up`,
           description: `Ten ${data.exam.name} questions in the exam's style with answers and solutions. No account needed.` };
}

export default async function TryExam({ params }: { params: Promise<{ code: string }> }) {
  const data = await loadExam((await params).code, false);
  if (!data) notFound();
  const e = data.exam;
  return (
    <>
      <p className="breadcrumb"><Link href="/try">← Try 10 questions</Link></p>
      <div className="list-head">
        <h1><Icon name="target" size={28} className="accent" /> {e.short_name}: try 10 questions</h1>
        <p className="muted">No account needed. Tap an answer for each question, then check. New questions every day.</p>
      </div>
      <TryQuiz code={e.code} examName={e.short_name} />
    </>
  );
}
