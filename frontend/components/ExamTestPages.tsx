import { TestRow, PaperRow } from "@/components/PublicTests";
import type { PublicTest } from "@/lib/api";
import { byArea } from "@/lib/testgroups";
import { natural, shortTitle } from "@/lib/testnames";

/** An exam's tests split by kind (the site search and the old area grouping use it). */
export function splitTests(tests: PublicTest[]) {
  const pyq = tests.filter((t) => t.kind === "previous_year").sort((a, b) => (b.pyq_year ?? 0) - (a.pyq_year ?? 0) || natural(a, b));
  const full = tests.filter((t) => t.kind === "full_length").sort(natural);
  const chapter = tests.filter((t) => t.kind === "topic_wise" || t.kind === "subject_wise");
  return { pyq, full, chapter, areas: byArea(chapter) };
}

export function PaperList({ tests }: { tests: PublicTest[] }) {
  return <ul className="paper-list card">{tests.map((t) => <PaperRow key={t.slug} t={t} />)}</ul>;
}

export function MockList({ tests, names }: { tests: PublicTest[]; names: string[] }) {
  return <ul className="paper-list card">{tests.map((t) => <TestRow key={t.slug} t={t} label={shortTitle(t.title, names)} />)}</ul>;
}
