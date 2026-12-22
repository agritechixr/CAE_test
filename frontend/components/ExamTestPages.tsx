import { notFound } from "next/navigation";
import ExamHead from "@/components/ExamHead";
import { type TileItem } from "@/components/ExamNav";
import { PaperRow, TestRow } from "@/components/PublicTests";
import { numbered } from "@/components/ExamTests";
import type { PublicTest } from "@/lib/api";
import { loadExam } from "@/lib/examinfo";
import { examGroups, type ExamGroup, groupQuery, pickGroup, testsForGroup } from "@/lib/groups";
import { byArea, chapterOf } from "@/lib/testgroups";
import { groupBy, natural, shortTitle } from "@/lib/testnames";

export const KINDS = [
  { key: "pyq", label: "Previous-year papers", short: "PYQ", icon: "scroll" as const },
  { key: "full", label: "Full-length mock tests", short: "Full mocks", icon: "file" as const },
  { key: "chapter", label: "Chapter-wise tests", short: "Chapter tests", icon: "target" as const },
];
export type KindKey = "pyq" | "full" | "chapter";

const plural = (n: number, one: string, many = `${one}s`) => `${n} ${n === 1 ? one : many}`;

/** An exam's tests split the way the pages show them. */
export function splitTests(tests: PublicTest[]) {
  const pyq = tests.filter((t) => t.kind === "previous_year").sort((a, b) => (b.pyq_year ?? 0) - (a.pyq_year ?? 0) || natural(a, b));
  const full = tests.filter((t) => t.kind === "full_length").sort(natural);
  const chapter = tests.filter((t) => t.kind === "topic_wise" || t.kind === "subject_wise");
  return { pyq, full, chapter, areas: byArea(chapter) };
}

/** An exam's tests; for an exam with functional groups, only those of the group in ?g= (common ones included). */
export async function loadExamTests(code: string, g?: string | string[]) {
  const data = await loadExam(code);
  if (!data) notFound();
  const groups = examGroups(data.exam);
  const group = pickGroup(groups, g);
  const tests = group ? testsForGroup(data.tests, group, groups) : data.tests;
  return { ...data, tests, groups, group, q: groupQuery(group), split: splitTests(tests),
           names: [data.exam.name, data.exam.short_name] };
}

/** The three kinds as big tiles, with real counts; a kind with no test is left out. */
export function kindTiles(code: string, s: ReturnType<typeof splitTests>, q = ""): TileItem[] {
  const years = s.pyq.map((t) => t.pyq_year).filter((y): y is number => !!y);
  const span = years.length ? (Math.min(...years) === Math.max(...years) ? `${years[0]}` : `${Math.min(...years)}–${Math.max(...years)}`) : "";
  const out: TileItem[] = [];
  if (s.pyq.length) out.push({ href: `/mock-tests/${code}/pyq${q}`, icon: "scroll", title: "Previous-year papers (PYQ)",
    note: `Real papers${span ? ` from ${span}` : ""}, in exam time, with solutions`, meta: plural(s.pyq.length, "paper"),
    badge: s.pyq.some((t) => t.is_free) ? "Free" : undefined });
  if (s.full.length) out.push({ href: `/mock-tests/${code}/full${q}`, icon: "file", title: "Full-length mock tests",
    note: "The whole paper in the real pattern and time, with rank", meta: plural(s.full.length, "mock"),
    badge: s.full.some((t) => t.is_free) ? "Free" : undefined });
  if (s.chapter.length) out.push({ href: `/mock-tests/${code}/chapter${q}`, icon: "target", title: "Chapter-wise tests",
    note: `One chapter at a time, in ${plural(s.areas.length, "area")}`, meta: plural(s.chapter.length, "test"),
    badge: s.chapter.some((t) => t.is_free) ? "Free" : undefined });
  return out;
}

/** Previous and next kinds that this exam has. */
export function kindNeighbours(code: string, s: ReturnType<typeof splitTests>, key: KindKey, q = "") {
  const have = KINDS.filter((k) => s[k.key as KindKey].length > 0);
  const i = have.findIndex((k) => k.key === key);
  const at = (k?: (typeof KINDS)[number]) => k && { href: `/mock-tests/${code}/${k.key}${q}`, label: k.label };
  return { prev: at(have[i - 1]), next: at(have[i + 1]) };
}

export function KindHead({ exam, label, more, group }: { exam: { code: string; short_name: string; name: string }; label: string;
                                                         more?: { label: string; href?: string }[]; group?: ExamGroup }) {
  const q = groupQuery(group);
  return <ExamHead exam={exam} section="mock-tests" backLabel="All exams"
                   crumbs={[{ label: `${exam.short_name} mock tests`, href: `/mock-tests/${exam.code}` },
                            ...(group ? [{ label: group.name, href: `/mock-tests/${exam.code}${q}` }] : []),
                            ...(more ? [{ label, href: `/mock-tests/${exam.code}/chapter${q}` }, ...more] : [{ label }])]} />;
}

export function PaperList({ tests }: { tests: PublicTest[] }) {
  return <ul className="paper-list card">{tests.map((t) => <PaperRow key={t.slug} t={t} />)}</ul>;
}

export function MockList({ tests, names }: { tests: PublicTest[]; names: string[] }) {
  return <ul className="paper-list card">{tests.map((t) => <TestRow key={t.slug} t={t} label={shortTitle(t.title, names)} />)}</ul>;
}

/** One area's chapter tests, chapter by chapter. */
export function AreaChapters({ tests, names }: { tests: PublicTest[]; names: string[] }) {
  return (
    <div className="area-body">
      {groupBy(tests, chapterOf).map(([chapter, rows]) => (
        <div key={chapter} className="chapter-block card">
          <h4 className="chapter-head">{shortTitle(chapter, names)} <span className="muted small">· {rows.length}</span></h4>
          <ul className="paper-list inner">
            {numbered(rows.sort(natural).map((t) => (
              [t, shortTitle(t.topic && t.topic !== chapter ? t.topic : t.title, names)] as const
            ))).map(([t, label]) => <TestRow key={t.slug} t={t} label={label} />)}
          </ul>
        </div>
      ))}
    </div>
  );
}
