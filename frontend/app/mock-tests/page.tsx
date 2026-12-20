import type { Metadata } from "next";
import Link from "next/link";
import ExamDropList, { type DropItem } from "@/components/ExamDropList";
import Icon from "@/components/Icon";
import { TestRow } from "@/components/PublicTests";
import { loadExams, pickExam } from "@/lib/examinfo";
import { groupBy, natural, shortTitle } from "@/lib/testnames";

export const dynamic = "force-dynamic";
export const metadata: Metadata = { title: "Mock tests", description: "Full-length mock tests and chapter-wise tests for GATE AG, ICAR PG, BPSC AE, UPPSC AE, RPSC AAE, CWC and ICAR T-3/T-4, with rank and percentile." };

/** Mock tests only: one row per exam; open a row to see its full-length and topic-wise tests. */
export default async function MockTestsPage({ searchParams }: { searchParams: Promise<{ exam?: string }> }) {
  const data = await loadExams();
  const open = data ? pickExam(data.exams, (await searchParams).exam) : null;

  const items: DropItem[] = (data?.exams ?? []).map((e) => {
    const names = [e.name, e.short_name];
    const mine = data!.tests.filter((t) => t.exam_code === e.code);
    const full = mine.filter((t) => t.kind === "full_length").sort(natural);
    const topic = mine.filter((t) => t.kind === "topic_wise" || t.kind === "subject_wise");
    const subjects = groupBy(topic, (t) => t.subject ?? "Other topics");
    const total = full.length + topic.length;
    return {
      code: e.code,
      category: e.category,
      empty: total === 0,
      summary: (
        <>
          <span className="exam-drop-name"><b>{e.short_name}</b><span className="muted small">{e.name}</span></span>
          <span className={`exam-drop-count${total ? "" : " none"}`}>
            {total ? [full.length && `${full.length} full-length`, topic.length && `${topic.length} topic-wise`].filter(Boolean).join(" · ") : "Coming soon"}
          </span>
        </>
      ),
      body: (
        <>
          {total === 0 && (
            <p className="muted">Mock tests for {e.short_name} are being prepared. Meanwhile, try its{" "}
              <Link href={`/papers?exam=${e.code}`}>previous-year papers</Link>.</p>
          )}
          {full.length > 0 && (
            <details className="sub-drop" open>
              <summary><Icon name="file" size={18} /> Full-length tests <span className="muted small">{full.length}</span></summary>
              <ul className="paper-list">{full.map((t) => <TestRow key={t.slug} t={t} label={shortTitle(t.title, names)} />)}</ul>
            </details>
          )}
          {topic.length > 0 && (
            <details className="sub-drop" open={full.length === 0}>
              <summary><Icon name="target" size={18} /> Topic-wise tests <span className="muted small">{topic.length}</span></summary>
              <div className="accordion">
                {subjects.map(([s, list]) => (
                  <details key={s}>
                    <summary>
                      <span>{s}{list.some((t) => t.is_free) && <span className="chip free">Free</span>}</span>
                      <span className="muted small">{list.length} test{list.length === 1 ? "" : "s"}</span>
                    </summary>
                    <ul className="paper-list inner">
                      {list.sort(natural).map((t) => <TestRow key={t.slug} t={t} label={shortTitle(t.topic ?? t.title, names)} />)}
                    </ul>
                  </details>
                ))}
              </div>
            </details>
          )}
          <div className="exam-drop-links">
            <Link href={`/syllabus?exam=${e.code}`}>Syllabus →</Link>
            <Link href={`/papers?exam=${e.code}`}>Previous-year papers →</Link>
          </div>
        </>
      ),
    };
  });

  return (
    <>
      <div className="list-head">
        <h1><Icon name="file" size={28} className="accent" /> Mock tests</h1>
        <p className="muted">
          Full-length tests in the real exam pattern and time, and short topic-wise tests to practise one subject at a time.
          Click an exam to see its tests.
        </p>
      </div>
      {!data ? (
        <div className="notice">Tests could not be loaded just now. Please refresh the page in a minute.</div>
      ) : (
        <ExamDropList items={items} open={open} />
      )}
    </>
  );
}
