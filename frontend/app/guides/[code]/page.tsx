import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import ExamAbout from "@/components/ExamAbout";
import ExamHead from "@/components/ExamHead";
import { api } from "@/lib/api";
import { BLANK_CUT_EXAM, loadExam, type ExamInfo } from "@/lib/examinfo";
import { rupees } from "@/lib/series";
import { SITE_NAME, SITE_URL } from "@/lib/site";

export const dynamic = "force-dynamic";

export async function generateMetadata({ params }: { params: Promise<{ code: string }> }): Promise<Metadata> {
  const data = await loadExam((await params).code, false);
  if (!data) return { title: "Preparation guide" };
  const e = data.exam;
  return {
    title: `${e.short_name} syllabus, exam pattern and preparation guide`,
    description: `How to prepare for ${e.name}: exam pattern, marking, chapter-wise syllabus, previous-year papers and a study plan.`,
    alternates: { canonical: `${SITE_URL}/guides/${e.code}` },
  };
}

const plural = (n: number, one: string, many = `${one}s`) => `${n} ${n === 1 ? one : many}`;

function faqs(e: ExamInfo, counts: { pyq: number; full: number; chapter: number }): { q: string; a: string }[] {
  const out: { q: string; a: string }[] = [];
  for (const p of e.patterns) {
    const name = e.patterns.length > 1 ? `${e.short_name} ${p.name}` : e.short_name;
    const parts = [p.questions != null && `${p.questions} questions`, p.marks != null && `${p.marks} marks`, `${p.duration} minutes`]
      .filter(Boolean).join(", ");
    out.push({ q: `What is the pattern of ${name}?`, a: `${parts}. Marking: ${p.marking}.` });
  }
  const neg = e.patterns.map((p) => p.marking).join(" ");
  out.push({
    q: `Is there negative marking in ${e.short_name}?`,
    a: e.code === BLANK_CUT_EXAM
      ? "Not for a wrong answer. But 1/3 mark is cut for every question where none of the five options A to E is marked. If you do not want to answer, mark E: it costs nothing. Never leave a question blank."
      : /no negative/i.test(neg) && !/(1\/3|1\/4|¼|⅓|-1|−)/.test(neg)
      ? "No, as per the pattern on this site. Check the official notification of your year."
      : `Yes. ${e.patterns.map((p) => (e.patterns.length > 1 ? `${p.name}: ${p.marking}` : p.marking)).join("; ")}. Leave a question blank when you cannot narrow the options down.`,
  });
  out.push({
    q: `Which subjects are in the ${e.short_name} syllabus?`,
    a: `${e.subjects.map((s) => s.name).join(", ")}. The full topic list is on the syllabus page.`,
  });
  if (counts.pyq) out.push({ q: `Where can I practise ${e.short_name} previous-year papers?`,
    a: `${plural(counts.pyq, "previous-year paper")} of ${e.short_name} are on ${SITE_NAME} as timed online tests with answers and solutions.` });
  out.push({ q: `How many mock tests should I take before ${e.short_name}?`,
    a: "Take one full-length mock a week in the last two to three months, under exam time, and review every mistake the same day. Between mocks, use chapter tests for the topics you got wrong." });
  return out;
}

/** A preparation guide for one exam, built from the exam's real pattern and syllabus and the tests on the site. */
export default async function GuidePage({ params }: { params: Promise<{ code: string }> }) {
  const { code } = await params;
  const data = await loadExam(code);
  if (!data) notFound();
  const { exam: e, tests } = data;
  const n = (kinds: string[]) => tests.filter((t) => kinds.includes(t.kind)).length;
  const counts = { pyq: n(["previous_year"]), full: n(["full_length"]), chapter: n(["topic_wise", "subject_wise"]) };
  const years = tests.filter((t) => t.kind === "previous_year" && t.pyq_year).map((t) => t.pyq_year!);
  const pack = (await api.packs().catch(() => [])).find((p) => p.exam_code === e.code && !p.is_free && p.price_paise > 0);
  const early = await api.earlyOffer().catch(() => null);
  const weighted = e.subjects.filter((s) => s.weightage != null).sort((a, b) => (b.weightage ?? 0) - (a.weightage ?? 0));
  const qa = faqs(e, counts);
  const jsonLd = {
    "@context": "https://schema.org", "@type": "FAQPage",
    mainEntity: qa.map(({ q, a }) => ({ "@type": "Question", name: q, acceptedAnswer: { "@type": "Answer", text: a } })),
  };

  return (
    <>
      <ExamHead exam={e} backLabel="Preparation guides" back="/guides" crumbs={[{ label: e.short_name }]} />
      <ExamAbout code={e.code} />
      <article className="guide">
        <h2>{e.short_name} syllabus, exam pattern and preparation guide</h2>
        <p className="lead">
          {e.name}{e.conducting_body ? `, conducted by ${e.conducting_body},` : ""} tests {e.subjects.length} subjects.
          This guide sums up the pattern, the syllabus and a study plan, with the practice material on this site.
          Patterns can change from year to year: always confirm with the official notification of your year.
        </p>

        <h3>Exam pattern</h3>
        <div className="table-wrap">
          <table>
            <thead><tr>{e.patterns.length > 1 && <th>Paper</th>}<th>Questions</th><th>Marks</th><th>Time</th><th>Marking</th></tr></thead>
            <tbody>
              {e.patterns.map((p) => (
                <tr key={p.name}>{e.patterns.length > 1 && <td>{p.name}</td>}<td>{p.questions ?? "—"}</td><td>{p.marks ?? "—"}</td>
                  <td>{p.duration} min</td><td>{p.marking}</td></tr>
              ))}
            </tbody>
          </table>
        </div>

        <h3>Syllabus at a glance</h3>
        {weighted.length > 0 && (
          <p>Approximate share of marks: {weighted.map((s) => `${s.name} ~${s.weightage}%`).join(", ")}. Give more
            hours to the subjects with the bigger share, but do not skip any: every subject brings easy marks.</p>
        )}
        <ul className="guide-subjects">
          {e.subjects.map((s) => (
            <li key={s.name}><b>{s.name}</b>{s.general && <span className="badge">General</span>}
              <span className="muted small"> · {plural(s.topics.length, "topic")}</span>
              {s.topics.length > 0 && <span className="muted small">: {s.topics.slice(0, 6).join(", ")}{s.topics.length > 6 ? ", …" : ""}</span>}</li>
          ))}
        </ul>
        <p><Link href={`/syllabus/${e.code}`}>Full {e.short_name} syllabus, topic by topic →</Link></p>

        <h3>How to prepare: a plan in five steps</h3>
        <ol className="guide-steps">
          <li><b>Read the syllabus and mark what you know.</b> Tick each topic as strong, average or new. Plan the
            weeks so every topic is covered at least twice before the exam.</li>
          <li><b>Solve previous-year papers early.</b>{" "}
            {counts.pyq > 0 ? <>Take one of the {plural(counts.pyq, "past paper")}{years.length ? ` (${Math.min(...years) === Math.max(...years) ? years[0] : `${Math.min(...years)}–${Math.max(...years)}`})` : ""} as
              a timed test in the first week: it shows the level and the topics that repeat.{" "}
              <Link href={`/papers/${e.code}`}>Previous-year papers →</Link></>
              : <>Past questions show the level and the topics that repeat; ours are being added.</>}</li>
          <li><b>Learn chapter by chapter and test each one.</b>{" "}
            {counts.chapter > 0 ? <>After each chapter, take its chapter test ({plural(counts.chapter, "chapter test")} on this site) and
              re-read the solutions of every question you missed. <Link href={`/mock-tests/${e.code}`}>Chapter tests →</Link></>
              : <>Write a short test for yourself after each chapter.</>}</li>
          <li><b>Take full-length mocks under exam time.</b>{" "}
            {counts.full > 0 ? <>Start one full mock a week in the last two to three months ({plural(counts.full, "full-length mock")} open now,
              in the real pattern and time), and two a week in the last month.</> : <>Practise full papers in exam time.</>}{" "}
            {e.code === BLANK_CUT_EXAM
              ? "Never leave a question blank: 1/3 mark is cut for it. Mark an answer, or E if you do not want to answer."
              : "Learn when to skip a question: with negative marking, a wrong guess costs marks."}</li>
          <li><b>Review mistakes the same day.</b> Keep a notebook of formulas, standard values and facts you got
            wrong; read it every week. Your result page shows your weak topics and the chapter tests to practise them.</li>
        </ol>

        <h3>Practise every day</h3>
        <p>The free <Link href="/daily-quiz">daily quiz</Link> gives 5 previous-year questions with worked solutions
          every day. Exam dates and forms are listed under <Link href={`/notices?exam=${e.code}`}>{e.short_name} notifications</Link>.</p>

        {pack && (
          <div className="guide-pack card">
            <p><b>{pack.title}</b>: every previous-year paper, full-length mock and chapter test of {e.short_name}{early && early.left > 0 ? "" : " for one year"},
              with solutions, ranks and new tests as they are added.</p>
            <Link className="button" href={`/series/${pack.slug}`}>
              {early && early.left > 0 ? `Free for the first ${early.total} students: open the pack` : `See the pack · ${rupees(pack.offer_price_paise ?? pack.price_paise)}`}</Link>
          </div>
        )}

        <h3>Common questions</h3>
        <div className="accordion">
          {qa.map(({ q, a }) => (
            <details key={q}><summary><span>{q}</span></summary><p className="guide-answer">{a}</p></details>
          ))}
        </div>
        <script type="application/ld+json" dangerouslySetInnerHTML={{ __html: JSON.stringify(jsonLd).replace(/</g, "\\u003c") }} />
      </article>
    </>
  );
}
