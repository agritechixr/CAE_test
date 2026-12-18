import type { Metadata } from "next";
import Link from "next/link";
import { TestTile, groupBy, natural } from "@/components/PublicTests";
import { byCategory, loadExams, pickExam } from "@/lib/examinfo";

export const dynamic = "force-dynamic";
export const metadata: Metadata = { title: "Mock tests · AgriEngg Mock Tests" };

/** Mock tests only: one row per exam; open a row to see its full-length and topic-wise tests. */
export default async function MockTestsPage({ searchParams }: { searchParams: Promise<{ exam?: string }> }) {
  const data = await loadExams();
  const open = data ? pickExam(data.exams, (await searchParams).exam) : null;

  return (
    <>
      <div className="list-head">
        <h1>📝 Mock tests</h1>
        <p className="muted">
          Full-length tests in the real exam pattern and time, and short topic-wise tests to practise one subject at a time.
          Click an exam to see its tests.
        </p>
      </div>
      {!data ? (
        <div className="notice">Tests could not be loaded just now. Please refresh the page in a minute.</div>
      ) : byCategory(data.exams).map(([category, exams]) => (
        <section key={category} className="list-group">
          <h2 className="list-group-title">{category}</h2>
          {exams.map((e) => {
            const mine = data.tests.filter((t) => t.exam_code === e.code);
            const full = mine.filter((t) => t.kind === "full_length").sort(natural);
            const topic = mine.filter((t) => t.kind === "topic_wise" || t.kind === "subject_wise");
            const subjects = groupBy(topic, (t) => t.subject ?? "Other topics");
            const total = full.length + topic.length;
            return (
              <details key={e.code} id={e.code} className="exam-drop" open={open === e.code}>
                <summary>
                  <span className="exam-drop-name"><b>{e.short_name}</b><span className="muted small">{e.name}</span></span>
                  <span className={`exam-drop-count${total ? "" : " none"}`}>
                    {total ? [full.length && `${full.length} full-length`, topic.length && `${topic.length} topic-wise`].filter(Boolean).join(" · ") : "Coming soon"}
                  </span>
                </summary>
                <div className="exam-drop-body">
                  {total === 0 && (
                    <p className="muted">Mock tests for {e.short_name} are being prepared. Meanwhile, try its{" "}
                      <Link href={`/papers?exam=${e.code}`}>previous-year papers</Link>.</p>
                  )}
                  {full.length > 0 && (
                    <details className="sub-drop" open>
                      <summary>📄 Full-length tests <span className="muted small">{full.length}</span></summary>
                      <div className="grid">{full.map((t) => <TestTile key={t.slug} t={t} />)}</div>
                    </details>
                  )}
                  {topic.length > 0 && (
                    <details className="sub-drop" open={full.length === 0}>
                      <summary>🎯 Topic-wise tests <span className="muted small">{topic.length}</span></summary>
                      <div className="accordion">
                        {subjects.map(([s, list]) => (
                          <details key={s}>
                            <summary>
                              <span>{s}{list.some((t) => t.is_free) && <span className="badge free">Free</span>}</span>
                              <span className="muted small">{list.length} test{list.length === 1 ? "" : "s"}</span>
                            </summary>
                            <div className="grid inner">
                              {list.sort(natural).map((t) => <TestTile key={t.slug} t={t} label={t.topic ?? t.title} />)}
                            </div>
                          </details>
                        ))}
                      </div>
                    </details>
                  )}
                  <div className="exam-drop-links">
                    <Link href={`/syllabus?exam=${e.code}`}>Syllabus →</Link>
                    <Link href={`/papers?exam=${e.code}`}>Previous-year papers →</Link>
                    <Link href="/student/tests">My mock tests (after login) →</Link>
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
