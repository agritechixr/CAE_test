import type { Metadata } from "next";
import { PrevNext } from "@/components/ExamNav";
import { KindHead, kindNeighbours, loadExamTests, PaperList } from "@/components/ExamTestPages";
import { loadExam } from "@/lib/examinfo";

export const dynamic = "force-dynamic";

export async function generateMetadata({ params }: { params: Promise<{ code: string }> }): Promise<Metadata> {
  const data = await loadExam((await params).code, false);
  return { title: data ? `${data.exam.short_name} previous year question papers with solutions` : "Previous-year papers" };
}

export default async function Page({ params }: { params: Promise<{ code: string }> }) {
  const { exam, split } = await loadExamTests((await params).code);
  const { prev, next } = kindNeighbours(exam.code, split, "pyq");
  return (
    <>
      <KindHead exam={exam} label="Previous-year papers" />
      <div className="tiles-head"><h2>Previous-year papers</h2><span className="muted small">{split.pyq.length}</span></div>
      {split.pyq.length ? <PaperList tests={split.pyq} /> : <p className="muted">None yet for {exam.short_name}.</p>}
      <PrevNext prev={prev} next={next} />
    </>
  );
}
