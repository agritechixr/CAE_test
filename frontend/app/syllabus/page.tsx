import type { Metadata } from "next";
import Link from "next/link";
import { byCategory, loadExams, pickExam } from "@/lib/examinfo";

export const dynamic = "force-dynamic";
export const metadata: Metadata = { title: "Syllabus · AgriEngg Mock Tests" };

/** Syllabus only: one row per exam; open a row to see that exam's pattern and whole syllabus. */
export default async function SyllabusPage({ searchParams }: { searchParams: Promise<{ exam?: string }> }) {
  const data = await loadExams(false);
  const open = data ? pickExam(data.exams, (await searchParams).exam) : null;

  return (
    <>
      <div className="list-head">
        <h1>📘 Syllabus</h1>
        <p className="muted">The official syllabus of each exam, subject by subject. Click an exam to see its syllabus.</p>
      </div>
      {!data ? (
        <div className="notice">The syllabus could not be loaded just now. Please refresh the page in a minute.</div>
      ) : byCategory(data.exams).map(([category, exams]) => (
        <section key={category} className="list-group">
          <h2 className="list-group-title">{category}</h2>
          {exams.map((e) => {
            const topics = e.subjects.reduce((n, s) => n + s.topics.length, 0);
            return (
              <details key={e.code} id={e.code} className="exam-drop" open={open === e.code}>
                <summary>
                  <span className="exam-drop-name"><b>{e.short_name}</b><span className="muted small">{e.name}</span></span>
                  <span className="exam-drop-count">{e.subjects.length} subjects{topics > 0 && ` · ${topics} topics`}</span>
                </summary>
                <div className="exam-drop-body">
                  {e.patterns.map((p) => (
                    <div key={p.name} className="glance">
                      {e.patterns.length > 1 && <div className="glance-name">{p.name}</div>}
                      <div className="pills">
                        {p.questions != null && <span className="pill">❓ {p.questions} questions</span>}
                        {p.marks != null && <span className="pill">🏆 {p.marks} marks</span>}
                        <span className="pill">⏱ {p.duration} min</span>
                        <span className={`pill${/no negative/i.test(p.marking) ? " ok" : " warn"}`}>{p.marking}</span>
                      </div>
                    </div>
                  ))}
                  <div className="accordion">
                    {e.subjects.map((s) => (
                      <details key={s.name}>
                        <summary>
                          <span>{s.name}{s.general && <span className="badge">General</span>}</span>
                          <span className="muted small">{s.weightage != null && <>~{s.weightage}% · </>}{s.topics.length} topics</span>
                        </summary>
                        {s.topics.length > 0 ? (
                          <div className="topic-chips">{s.topics.map((t) => <span key={t} className="topic-chip">{t}</span>)}</div>
                        ) : <p className="muted small topic-none">See the full syllabus for details.</p>}
                      </details>
                    ))}
                  </div>
                  <div className="exam-drop-links">
                    <Link href={`/exams/${e.code}`}>Full syllabus, pattern and official PDF →</Link>
                    <Link href={`/papers?exam=${e.code}`}>Previous-year papers →</Link>
                    <Link href={`/mock-tests?exam=${e.code}`}>Mock tests →</Link>
                  </div>
                </div>
              </details>
            );
          })}
        </section>
      ))}
    </>
  );
}
