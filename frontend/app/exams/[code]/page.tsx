import Link from "next/link";
import { notFound } from "next/navigation";
import { api, type ExaminationDetail, type Topic } from "@/lib/api";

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
      {links.map(({ subject, weightage_percent }) => (
        <details key={subject.id}>
          <summary>
            {subject.name}
            {weightage_percent && <span className="muted"> · ~{Number(weightage_percent)}% weightage</span>}
          </summary>
          {subject.description && <p className="subject-note">{subject.description}</p>}
          {subject.topics.length > 0 ? (
            <TopicList topics={subject.topics} />
          ) : (
            <p className="muted">No topic list in the official syllabus.</p>
          )}
        </details>
      ))}
    </>
  );
}

export default async function ExamPage({ params }: { params: Promise<{ code: string }> }) {
  const { code } = await params;
  const exam = await api.examination(code);
  if (!exam) notFound();

  return (
    <>
      <p className="muted breadcrumb">
        <Link href="/syllabus">Syllabus</Link>
        {exam.category && <> › {exam.category.name}</>}
      </p>
      <h1>{exam.name}</h1>
      {exam.description && <p className="muted">{exam.description}</p>}
      <div className="exam-drop-links top">
        <Link href={`/papers?exam=${exam.code}`}>📜 Previous-year papers →</Link>
        <Link href={`/mock-tests?exam=${exam.code}`}>📝 Mock tests →</Link>
      </div>

      <h2>Examination pattern</h2>
      {exam.patterns.length === 0 && <p className="muted">Pattern not yet published.</p>}
      {exam.patterns.map((p) => (
        <div key={`${p.effective_from_year}-${p.name}`} className="card">
          <h3>{p.name} (from {p.effective_from_year})</h3>
          {!p.is_verified && (
            <div className="notice">Provisional: being checked against the official notification.</div>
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
