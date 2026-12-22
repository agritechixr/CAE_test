import type { Metadata } from "next";
import { PaperList } from "@/components/ExamTestPages";
import { Progress } from "@/components/LastVisit";
import { FlowHead } from "@/components/PaperPages";
import { loadPaper, paperPath } from "@/lib/paperflow";
import { groupBy, natural } from "@/lib/testnames";

export const dynamic = "force-dynamic";

export async function generateMetadata({ params }: { params: Promise<{ code: string; paper: string }> }): Promise<Metadata> {
  const { code, paper } = await params;
  const { flow } = await loadPaper(code, paper);
  return { title: `${flow.exam.short_name} previous year question papers with solutions` };
}

/** Previous-year papers, newest first; where an exam sets several subject papers in a year (ICAR PG), by subject. */
export default async function Pyq({ params }: { params: Promise<{ code: string; paper: string }> }) {
  const { code, paper: key } = await params;
  const { flow, paper, tests } = await loadPaper(code, key);
  const pyq = tests.filter((t) => t.kind === "previous_year").sort((a, b) => (b.pyq_year ?? 0) - (a.pyq_year ?? 0) || natural(a, b));
  const subjects = groupBy(pyq, (t) => t.paper ?? "");
  const many = subjects.length > 1;
  return (
    <>
      <FlowHead flow={flow} paper={paper} extra={[{ label: "Tests", href: `${paperPath(flow.exam.code, paper.key)}/tests` }, { label: "Previous-year papers" }]} />
      <div className="tiles-head"><h2>Previous-year papers</h2><span className="muted small">{pyq.length}</span></div>
      <Progress slugs={pyq.map((t) => t.slug)} />
      {pyq.length === 0 && <p className="muted">None yet for this paper.</p>}
      {many && (
        <nav className="pills jump" aria-label="Subject papers">
          {subjects.map(([s, l]) => <a key={s} className="pill" href={`#${encodeURIComponent(s || "other")}`}>{s || "Other"} · {l.length}</a>)}
        </nav>
      )}
      {many ? subjects.map(([s, l]) => (
        <section key={s} id={encodeURIComponent(s || "other")}>
          <h3>{s || "Other"} <span className="muted small">· {l.length}</span></h3>
          <PaperList tests={l} />
        </section>
      )) : pyq.length > 0 && <PaperList tests={pyq} />}
    </>
  );
}
