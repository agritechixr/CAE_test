import type { Metadata } from "next";
import Link from "next/link";
import { notFound } from "next/navigation";
import AdminOnly from "@/components/AdminOnly";
import ExamTests from "@/components/ExamTests";
import { TestRow } from "@/components/PublicTests";
import { api, type ExaminationDetail, type Topic } from "@/lib/api";
import { SITE_NAME, SITE_URL } from "@/lib/site";
import { rupees } from "@/lib/series";

export const dynamic = "force-dynamic";

function TopicList({ topics }: { topics: Topic[] }) {
  if (topics.length === 0) return null;
  return (
    <ul className="topics">
      {topics.map((t) => (
        <li key={t.id}>
          {t.name}
          <TopicList topics={t.subtopics} />
        </li>
      ))}
    </ul>
  );
}

function SubjectList({ links }: { links: ExaminationDetail["subject_links"] }) {
  return (
    <>
      {links.map(({ subject, weightage_percent }) => subject.topics.length === 0 ? (
        // No official topic list: show the subject alone, without an empty drop-down.
        <div key={subject.id} className="subject-plain">
          {subject.name}
          {weightage_percent && <span className="muted"> · ~{Number(weightage_percent)}% weightage</span>}
          {subject.description && <p className="subject-note">{subject.description}</p>}
        </div>
      ) : (
        <details key={subject.id}>
          <summary>
            {subject.name}
            {weightage_percent && <span className="muted"> · ~{Number(weightage_percent)}% weightage</span>}
          </summary>
          {subject.description && <p className="subject-note">{subject.description}</p>}
          <TopicList topics={subject.topics} />
        </details>
      ))}
    </>
  );
}

export async function generateMetadata({ params }: { params: Promise<{ code: string }> }): Promise<Metadata> {
  const { code } = await params;
  const exam = await api.examination(code).catch(() => null);
  if (!exam) return { title: "Exam not found" };
  const title = `${exam.short_name} syllabus, exam pattern and mock tests`;
  const description = `${exam.name}: official syllabus, exam pattern, previous-year papers, full-length mock tests `
    + `and chapter-wise tests with answers, explanations, rank and percentile. Start with a free test.`;
  const url = `${SITE_URL}/exams/${encodeURIComponent(exam.code)}`;
  return { title, description, alternates: { canonical: url }, openGraph: { title, description, url, type: "website" } };
}

export default async function ExamPage({ params }: { params: Promise<{ code: string }> }) {
  const { code } = await params;
  const exam = await api.examination(code);
  if (!exam) notFound();
  const [allTests, allPacks] = await Promise.all([api.tests().catch(() => []), api.packs().catch(() => [])]);
  const mine = allTests.filter((t) => t.exam_code === exam.code);
  const free = allTests.filter((t) => t.exam_code === exam.code && t.is_free).slice(0, 6);
  const packs = allPacks.filter((p) => p.exam_code === exam.code);
  const jsonLd = {
    "@context": "https://schema.org",
    "@type": "Course",
    name: `${exam.name}: mock tests and previous-year papers`,
    description: `Online mock tests, previous-year papers and chapter tests for ${exam.name}.`,
    url: `${SITE_URL}/exams/${encodeURIComponent(exam.code)}`,
    provider: { "@type": "Organization", name: SITE_NAME, url: SITE_URL },
    inLanguage: "en-IN",
    ...(packs[0] ? { offers: { "@type": "Offer", category: "Paid", priceCurrency: "INR",
                                price: ((packs[0].offer_price_paise ?? packs[0].price_paise) / 100).toFixed(0) } } : {}),
    hasCourseInstance: { "@type": "CourseInstance", courseMode: "online",
                         courseWorkload: "PT2H" },
  };

  return (
    <>
      <p className="muted breadcrumb">
        <Link href="/syllabus">Syllabus</Link>
        {exam.category && <> › {exam.category.name}</>}
      </p>
      <h1>{exam.name}</h1>
      {exam.description && <p className="muted">{exam.description}</p>}
      <script type="application/ld+json" dangerouslySetInnerHTML={{ __html: JSON.stringify(jsonLd).replace(/</g, "\\u003c") }} />
      <div className="exam-drop-links top">
        <Link href={`/papers?exam=${exam.code}`}>Previous-year papers →</Link>
        <Link href={`/mock-tests?exam=${exam.code}`}>Mock tests →</Link>
      </div>

      {(free.length > 0 || packs.length > 0) && (
        <section className="exam-start card">
          <h2>Start practising</h2>
          {free.length > 0 && (
            <>
              <p className="muted">Free tests for {exam.short_name}: no payment needed, just sign in.</p>
              <ul className="paper-list">{free.map((t) => <TestRow key={t.slug} t={t} label={t.title} />)}</ul>
            </>
          )}
          {packs.map((p) => (
            <p key={p.slug}>
              <Link className="button" href={`/series/${p.slug}`}>
                {p.title}: {p.test_count} tests · {rupees(p.offer_price_paise ?? p.price_paise)}
              </Link>
            </p>
          ))}
        </section>
      )}

      {mine.length > 0 && (
        <section id="tests" className="exam-all-tests">
          <h2>All tests</h2>
          <ExamTests tests={mine} names={[exam.name, exam.short_name]} />
        </section>
      )}

      <h2>Examination pattern</h2>
      {exam.patterns.length === 0 && <p className="muted">Pattern not yet published.</p>}
      {exam.patterns.map((p) => (
        <div key={`${p.effective_from_year}-${p.name}`} className="card">
          <h3>{p.name} (from {p.effective_from_year})</h3>
          {!p.is_verified && (
            <AdminOnly>
              <div className="notice">Admin only: provisional pattern, still to be checked against the official notification.</div>
            </AdminOnly>
          )}
          {p.blueprint.qualifying && (
            <p className="muted">Qualifying only: marks are used to shortlist candidates and do not count in the final merit.</p>
          )}
          <table>
            <tbody>
              <tr>
                <th>Duration</th>
                <td>{p.duration_minutes} minutes{p.blueprint.separately_timed && " (each section separately timed)"}</td>
              </tr>
              {p.total_questions && <tr><th>Questions</th><td>{p.total_questions}</td></tr>}
              {p.total_marks && <tr><th>Total marks</th><td>{Number(p.total_marks)}</td></tr>}
              <tr><th>Marking</th><td>{p.marking_scheme.name}</td></tr>
              {p.blueprint.contents && (
                <tr><th>Covers</th><td>{p.blueprint.contents.join(" + ")}</td></tr>
              )}
              {p.blueprint.sections?.map((s) => (
                <tr key={s.name}>
                  <th>{s.name}</th>
                  <td>
                    {s.questions} questions, {s.marks} marks
                    {s.duration_minutes && <>, {s.duration_minutes} min</>}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ))}

      <h2>Syllabus</h2>
      <SubjectList links={exam.subject_links.filter((l) => !l.is_general)} />

      {exam.subject_links.some((l) => l.is_general) && (
        <>
          <h2>General Hindi and General Studies</h2>
          <SubjectList links={exam.subject_links.filter((l) => l.is_general)} />
        </>
      )}

      {exam.syllabus_documents.length > 0 && (
        <section className="documents">
          <h2>Official syllabus</h2>
          <ul>
            {exam.syllabus_documents.map((d) => (
              <li key={d.url}>
                <a href={d.url} target="_blank" rel="noopener noreferrer">{d.title} (PDF)</a>
              </li>
            ))}
          </ul>
        </section>
      )}
    </>
  );
}
