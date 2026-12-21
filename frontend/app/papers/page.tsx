import type { Metadata } from "next";
import Link from "next/link";
import ExamCards, { type ExamCardItem } from "@/components/ExamCards";
import Icon from "@/components/Icon";
import { PaperRow, StatusLabel } from "@/components/PublicTests";
import { loadExams, pickExam } from "@/lib/examinfo";
import { groupBy } from "@/lib/testnames";

export const dynamic = "force-dynamic";
export const metadata: Metadata = { title: "Previous-year papers", description: "Previous-year question papers of GATE AG, ICAR PG, BPSC AE, UPPSC AE, RPSC AAE and CWC as online tests, with answers and explanations." };

const span = (years: number[]) => {
  const lo = Math.min(...years), hi = Math.max(...years);
  return lo === hi ? `${lo}` : `${lo}–${hi}`;
};

/** Previous-year papers only: one card per exam; open a card to see its papers, newest first. */
export default async function PapersPage({ searchParams }: { searchParams: Promise<{ exam?: string }> }) {
  const data = await loadExams();
  const open = data ? pickExam(data.exams, (await searchParams).exam) : null;

  const items: ExamCardItem[] = (data?.exams ?? []).map((e) => {
    const papers = data!.tests.filter((t) => t.exam_code === e.code && t.kind === "previous_year")
      .sort((a, b) => (b.pyq_year ?? 0) - (a.pyq_year ?? 0) || a.title.localeCompare(b.title, undefined, { numeric: true }));
    const years = papers.map((t) => t.pyq_year ?? 0).filter(Boolean);
    // Exams that set several papers a year (ICAR PG: one per subject) list them by paper.
    const groups = groupBy(papers, (t) => t.paper ?? "").sort(([a], [b]) => (a === "" ? -1 : b === "" ? 1 : a.localeCompare(b)));
    return {
      code: e.code,
      category: e.category,
      short: e.short_name,
      name: e.name,
      empty: papers.length === 0,
      chips: [[papers.length, papers.length === 1 ? "Paper" : "Papers"], [years.length ? span(years) : "", ""],
        [papers.filter((t) => t.is_free).length, "Free"]],
      packSlug: papers.flatMap((t) => t.unlock_with).find((p) => !p.is_free)?.slug ?? null,
      body: (
        <>
          {papers.length === 0 ? (
            <p className="muted">Past papers for {e.short_name} are being added. Meanwhile, try its{" "}
              <Link href={`/mock-tests?exam=${e.code}`}>mock tests</Link>.</p>
          ) : groups.length > 1 ? (
            <div className="accordion">
              {groups.map(([name, list]) => {
                const free = list.find((t) => t.is_free);
                return (
                  <details key={name || "main"}>
                    <summary>
                      <span>{name || e.short_name}{free && <StatusLabel t={free} />}</span>
                      <span className="muted small">{list.length} paper{list.length === 1 ? "" : "s"}</span>
                    </summary>
                    <ul className="paper-list inner">{list.map((t) => <PaperRow key={t.slug} t={t} />)}</ul>
                  </details>
                );
              })}
            </div>
          ) : (
            <ul className="paper-list">{papers.map((t) => <PaperRow key={t.slug} t={t} />)}</ul>
          )}
          <div className="exam-drop-links">
            <Link href={`/syllabus?exam=${e.code}`}>Syllabus →</Link>
            <Link href={`/mock-tests?exam=${e.code}`}>Mock tests →</Link>
          </div>
        </>
      ),
    };
  });

  return (
    <>
      <div className="list-head">
        <h1><Icon name="scroll" size={28} className="accent" /> Previous-year papers</h1>
        <p className="muted">
          Real past papers as timed tests in the exam&apos;s own pattern, with answers and worked solutions.
          Click an exam to see its papers.
        </p>
      </div>
      {!data ? (
        <div className="notice">Papers could not be loaded just now. Please refresh the page in a minute.</div>
      ) : (
        <ExamCards items={items} open={open} action="View papers" />
      )}
    </>
  );
}
