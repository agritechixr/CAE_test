import type { Metadata } from "next";
import Link from "next/link";
import { PaperRow, groupBy } from "@/components/PublicTests";
import { byCategory, loadExams, pickExam } from "@/lib/examinfo";

export const dynamic = "force-dynamic";
export const metadata: Metadata = { title: "Previous-year papers · AgriEngg Mock Tests" };

/** Previous-year papers only: one row per exam; open a row to see its papers, newest first. */
export default async function PapersPage({ searchParams }: { searchParams: Promise<{ exam?: string }> }) {
  const data = await loadExams();
  const open = data ? pickExam(data.exams, (await searchParams).exam) : null;

  return (
    <>
      <div className="list-head">
        <h1>📜 Previous-year papers</h1>
        <p className="muted">
          Real past papers as timed tests in the exam&apos;s own pattern, with answers and worked solutions.
          Click an exam to see its papers.
        </p>
      </div>
      {!data ? (
        <div className="notice">Papers could not be loaded just now. Please refresh the page in a minute.</div>
      ) : byCategory(data.exams).map(([category, exams]) => (
        <section key={category} className="list-group">
          <h2 className="list-group-title">{category}</h2>
          {exams.map((e) => {
            const papers = data.tests.filter((t) => t.exam_code === e.code && t.kind === "previous_year")
              .sort((a, b) => (b.pyq_year ?? 0) - (a.pyq_year ?? 0) || a.title.localeCompare(b.title, undefined, { numeric: true }));
            const years = papers.map((t) => t.pyq_year ?? 0).filter(Boolean);
            // Exams that set several papers a year (ICAR PG: one per subject) list them by paper.
            const groups = groupBy(papers, (t) => t.paper ?? "").sort(([a], [b]) => (a === "" ? -1 : b === "" ? 1 : a.localeCompare(b)));
            return (
              <details key={e.code} id={e.code} className="exam-drop" open={open === e.code}>
                <summary>
                  <span className="exam-drop-name"><b>{e.short_name}</b><span className="muted small">{e.name}</span></span>
                  <span className={`exam-drop-count${papers.length ? "" : " none"}`}>
                    {papers.length ? <>{papers.length} paper{papers.length === 1 ? "" : "s"}{years.length > 0 && ` · ${Math.min(...years) === Math.max(...years) ? years[0] : `${Math.min(...years)}–${Math.max(...years)}`}`}</> : "Coming soon"}
                  </span>
                </summary>
                <div className="exam-drop-body">
                  {papers.length === 0 ? (
                    <p className="muted">Past papers for {e.short_name} are being added. Meanwhile, try its{" "}
                      <Link href={`/mock-tests?exam=${e.code}`}>mock tests</Link>.</p>
                  ) : groups.length > 1 ? (
                    <div className="accordion">
                      {groups.map(([name, list]) => (
                        <details key={name || "main"}>
                          <summary>
                            <span>{name || e.short_name}{list.some((t) => t.is_free) && <span className="badge free">Free paper</span>}</span>
                            <span className="muted small">{list.length} paper{list.length === 1 ? "" : "s"}</span>
                          </summary>
                          <ul className="paper-list inner">{list.map((t) => <PaperRow key={t.slug} t={t} />)}</ul>
                        </details>
                      ))}
                    </div>
                  ) : (
                    <ul className="paper-list">{papers.map((t) => <PaperRow key={t.slug} t={t} />)}</ul>
                  )}
                  <div className="exam-drop-links">
                    <Link href={`/syllabus?exam=${e.code}`}>Syllabus →</Link>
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
