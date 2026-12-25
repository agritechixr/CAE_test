import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import MathText from "@/components/MathText";
import { plainLine, pyq, qNo } from "@/lib/free";
import { LETTERS } from "@/lib/practice";
import { SITE_URL } from "@/lib/site";

export const dynamic = "force-dynamic";

type P = { params: Promise<{ id: string }> };
const UUID = /^[0-9a-f-]{36}$/i;

export async function generateMetadata({ params }: P): Promise<Metadata> {
  const { id } = await params;
  const q = UUID.test(id) ? await pyq.question(id) : null;
  if (!q) return { title: "Question not found" };
  const title = `${q.short_name} ${q.year} ${qNo(q.number)}: ${plainLine(q.stem, 70)}`;
  return { title, description: `${plainLine(q.stem, 140)} Answer and solution.`, alternates: { canonical: `/pyq/q/${q.id}` } };
}

/** One previous-year question: the question, the answer, our solution, and the way to the timed paper. */
export default async function PyqQuestionPage({ params }: P) {
  const { id } = await params;
  const q = UUID.test(id) ? await pyq.question(id) : null;
  if (!q) notFound();
  const right = q.options.filter((o) => o.is_correct).map((o) => `(${LETTERS[o.position]})`).join(", ");
  const nat = q.type === "NAT" && q.nat_answer_min != null
    ? (q.nat_answer_min === q.nat_answer_max ? `${Number(q.nat_answer_min)}` : `${Number(q.nat_answer_min)} to ${Number(q.nat_answer_max)}`) + (q.nat_unit ? ` ${q.nat_unit}` : "")
    : null;
  const answerText = nat ?? right;
  const jsonLd = {
    "@context": "https://schema.org", "@type": "QAPage",
    mainEntity: { "@type": "Question", name: plainLine(q.stem, 110), text: plainLine(q.stem, 1000), answerCount: 1,
      acceptedAnswer: { "@type": "Answer", text: `${answerText}${q.solution ? `. ${plainLine(q.solution, 900)}` : ""}`,
        url: `${SITE_URL}/pyq/q/${q.id}` } },
  };
  return (
    <>
      <script type="application/ld+json" dangerouslySetInnerHTML={{ __html: JSON.stringify(jsonLd).replace(/</g, "\\u003c") }} />
      <p className="breadcrumb"><Link href="/pyq">Previous-year questions</Link> › <Link href={`/pyq/${q.code}/${q.year}`}>{q.short_name} {q.year}</Link> › {qNo(q.number) || "Question"}</p>
      <article className="card pyq-question">
        <h1 className="small muted">{q.short_name} {q.year} {qNo(q.number)} · {q.type === "NAT" ? "Numerical answer" : q.type === "MSQ" ? "More than one correct" : "Multiple choice"}</h1>
        <MathText text={q.stem} />
        {q.options.length > 0 && (
          <ul className="review-options">
            {q.options.map((o) => (
              <li key={o.position} className={o.is_correct ? "right" : ""}>
                <span className="option-letter">({LETTERS[o.position]})</span>
                <MathText text={o.content} />
                {o.is_correct && <span className="small tag">Correct answer</span>}
              </li>
            ))}
          </ul>
        )}
        <p><b>Answer: {answerText || "see the solution"}</b></p>
        {q.solution && <><h2>Solution</h2><MathText text={q.solution} /></>}
      </article>
      <nav className="sub-actions" aria-label="Other questions">
        {q.prev && <Link className="button secondary" href={`/pyq/q/${q.prev.id}`}>← {qNo(q.prev.number) || "Previous"}</Link>}
        {q.next && <Link className="button secondary" href={`/pyq/q/${q.next.id}`}>{qNo(q.next.number) || "Next"} →</Link>}
      </nav>
      <section className="card exam-start">
        <h2>Practise the whole paper</h2>
        <p className="muted">Take {q.short_name} {q.year} as a timed test in the real pattern, with your score and rank, or try
          ten questions now without signing up.</p>
        <p className="first-visit-actions">
          <Link className="button" href={`/papers/${q.code}`}>{q.short_name} papers as tests</Link>
          <Link className="button secondary" href={`/try/${q.code}`}>Try 10 questions free</Link>
        </p>
      </section>
    </>
  );
}
