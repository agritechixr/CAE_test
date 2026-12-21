import Link from "next/link";
import { PaperRow, StatusLabel } from "@/components/PublicTests";
import type { PublicTest } from "@/lib/api";
import { groupBy } from "@/lib/testnames";

/** An exam's previous-year papers, newest first; exams with several papers a year (ICAR PG) list them by paper. */
export default function ExamPapers({ code, short, tests }: { code: string; short: string; tests: PublicTest[] }) {
  const papers = byYear(tests);
  if (papers.length === 0) {
    return <p className="muted">Past papers for {short} are being added. Meanwhile, try its{" "}
      <Link href={`/mock-tests/${code}`}>mock tests</Link>.</p>;
  }
  const groups = groupBy(papers, (t) => t.paper ?? "").sort(([a], [b]) => (a === "" ? -1 : b === "" ? 1 : a.localeCompare(b)));
  if (groups.length < 2) return <ul className="paper-list">{papers.map((t) => <PaperRow key={t.slug} t={t} />)}</ul>;
  return (
    <div className="accordion">
      {groups.map(([name, list]) => {
        const free = list.find((t) => t.is_free);
        return (
          <details key={name || "main"} open={groups.length <= 3}>
            <summary>
              <span>{name || short}{free && <StatusLabel t={free} />}</span>
              <span className="muted small">{list.length} paper{list.length === 1 ? "" : "s"}</span>
            </summary>
            <ul className="paper-list inner">{list.map((t) => <PaperRow key={t.slug} t={t} />)}</ul>
          </details>
        );
      })}
    </div>
  );
}

/** Previous-year papers of a test list, newest first. */
export function byYear(tests: PublicTest[]): PublicTest[] {
  return tests.filter((t) => t.kind === "previous_year")
    .sort((a, b) => (b.pyq_year ?? 0) - (a.pyq_year ?? 0) || a.title.localeCompare(b.title, undefined, { numeric: true }));
}
