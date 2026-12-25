import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import { plainLine, pyq, qNo } from "@/lib/free";

export const dynamic = "force-dynamic";

type P = { params: Promise<{ code: string; year: string }> };

export async function generateMetadata({ params }: P): Promise<Metadata> {
  const { code, year } = await params;
  const paper = Number(year) ? await pyq.paper(code, Number(year)) : null;
  if (!paper) return { title: "Paper not found" };
  return { title: `${paper.short_name} ${paper.year} questions with answers and solutions`,
           description: `All ${paper.questions.length} questions of ${paper.short_name} ${paper.year}, each with the answer and a worked solution.`,
           alternates: { canonical: `/pyq/${paper.code}/${paper.year}` } };
}

/** One paper: every question as a link to its own page. */
export default async function PyqPaperPage({ params }: P) {
  const { code, year } = await params;
  const paper = Number(year) ? await pyq.paper(code, Number(year)) : null;
  if (!paper) notFound();
  return (
    <>
      <p className="breadcrumb"><Link href="/pyq">Previous-year questions</Link> › {paper.short_name} {paper.year}</p>
      <div className="list-head">
        <h1>{paper.short_name} {paper.year}: questions with answers</h1>
        <p className="muted">{paper.questions.length} questions. Open one to see its answer and solution. Want the timed
          paper with your rank? <Link href={`/papers/${paper.code}`}>Take it as a test →</Link></p>
      </div>
      <ol className="pyq-list">
        {paper.questions.map((q) => (
          <li key={q.id}>
            <Link href={`/pyq/q/${q.id}`}><b>{qNo(q.number) || "Question"}</b> {plainLine(q.stem)}</Link>
          </li>
        ))}
      </ol>
    </>
  );
}
