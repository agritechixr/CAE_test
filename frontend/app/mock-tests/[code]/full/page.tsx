import type { Metadata } from "next";
import { PrevNext } from "@/components/ExamNav";
import { KindHead, kindNeighbours, loadExamTests, MockList } from "@/components/ExamTestPages";
import { loadExam } from "@/lib/examinfo";

export const dynamic = "force-dynamic";

export async function generateMetadata({ params }: { params: Promise<{ code: string }> }): Promise<Metadata> {
  const data = await loadExam((await params).code, false);
  return { title: data ? `${data.exam.short_name} full-length mock tests` : "Full-length mock tests" };
}

export default async function Page({ params, searchParams }: { params: Promise<{ code: string }>; searchParams: Promise<{ g?: string }> }) {
  const { exam, group, q, split, names } = await loadExamTests((await params).code, (await searchParams).g);
  const { prev, next } = kindNeighbours(exam.code, split, "full", q);
  return (
    <>
      <KindHead exam={exam} label="Full-length mock tests" group={group} />
      <div className="tiles-head"><h2>Full-length mock tests</h2><span className="muted small">{split.full.length}</span></div>
      {split.full.length ? <MockList tests={split.full} names={names} /> : <p className="muted">None yet for {exam.short_name}.</p>}
      <PrevNext prev={prev} next={next} />
    </>
  );
}
