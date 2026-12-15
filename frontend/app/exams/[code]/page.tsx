import { notFound } from "next/navigation";
import { api, type Topic } from "@/lib/api";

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

export default async function ExamPage({ params }: { params: Promise<{ code: string }> }) {
  const { code } = await params;
  const exam = await api.examination(code);
  if (!exam) notFound();

  return (
    <>
      <h1>{exam.name}</h1>
      {exam.description && <p className="muted">{exam.description}</p>}

      <h2>Examination pattern</h2>
      {exam.patterns.length === 0 && <p className="muted">Pattern not yet published.</p>}
      {exam.patterns.map((p) => (
        <div key={p.effective_from_year} className="card">
          <h3>{p.name} (from {p.effective_from_year})</h3>
          {!p.is_verified && (
            <div className="notice">Provisional: being checked against the official notification.</div>
          )}
          <table>
            <tbody>
              <tr><th>Duration</th><td>{p.duration_minutes} minutes</td></tr>
              {p.total_questions && <tr><th>Questions</th><td>{p.total_questions}</td></tr>}
              {p.total_marks && <tr><th>Total marks</th><td>{Number(p.total_marks)}</td></tr>}
              <tr><th>Marking</th><td>{p.marking_scheme.name}</td></tr>
              {p.blueprint.sections?.map((s) => (
                <tr key={s.name}><th>{s.name}</th><td>{s.questions} questions, {s.marks} marks</td></tr>
              ))}
            </tbody>
          </table>
        </div>
      ))}

      <h2>Syllabus</h2>
      {exam.subject_links.map(({ subject, weightage_percent }) => (
        <details key={subject.id}>
          <summary>
            {subject.name}
            {weightage_percent && <span className="muted"> · ~{Number(weightage_percent)}% weightage</span>}
          </summary>
          <TopicList topics={subject.topics} />
        </details>
      ))}
    </>
  );
}
