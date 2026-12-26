/** Pieces of the exam → paper → Syllabus / Mock tests pages (lib/paperflow.ts). */
import Link from "next/link";
import ExamHead from "@/components/ExamHead";
import { initials, type TileItem, Tiles } from "@/components/ExamNav";
import { MakeMyPaper, Remember } from "@/components/LastVisit";
import type { PublicTest } from "@/lib/api";
import { type Crumb, examPath, type Flow, type Paper, type Pattern, paperPath, plural, type Section, testsOf, trail } from "@/lib/paperflow";

/** The exam's banner with the trail: Exams › exam › paper › …, on the Syllabus or the Mock tests tab. */
export function FlowHead({ flow, paper, extra, section = "tests" }: { flow: Flow; paper?: Paper; extra?: Crumb[]; section?: Section }) {
  return <ExamHead exam={flow.exam} section={section} backLabel="Exams" back="/exams" crumbs={trail(flow, paper, extra, section)} />;
}

/** On a paper's syllabus or tests page: remember it ("Last time you were on …") and offer "keep as your paper". */
export function PaperKeep({ flow, paper }: { flow: Flow; paper: Paper }) {
  const label = [flow.exam.short_name, paper.head?.name, flow.papers.length > 1 ? paper.name : undefined].filter(Boolean).join(" › ");
  const href = flow.papers.length > 1 ? paperPath(flow.exam.code, paper.key) : examPath(flow.exam.code);
  return <><Remember code={flow.exam.code} label={label} href={href} /><MakeMyPaper label={label} href={href} /></>;
}

/** "100 questions · 300 marks · 120 min · 1 deducted for a wrong answer" as pills. */
export function PatternPills({ p }: { p: Pattern }) {
  return (
    <div className="pills">
      {p.questions != null && <span className="pill">{p.questions} questions</span>}
      {p.marks != null && <span className="pill">{p.marks} marks</span>}
      <span className="pill">{p.duration} min</span>
      <span className={`pill${/no negative/i.test(p.marking) ? " ok" : " warn"}`}>{p.marking}</span>
      {p.qualifying && <span className="pill">Qualifying only</span>}
    </div>
  );
}

const short = (p?: Pattern) => p ? [p.questions != null && `${p.questions} Q`, p.marks != null && `${p.marks} marks`, `${p.duration} min`].filter(Boolean).join(" · ") : undefined;
const free = (tests: PublicTest[]) => (tests.some((t) => t.is_free) ? "Free" : undefined);

/** The Syllabus or Mock tests menu entry, step 2: the exam's papers, each opening straight to its syllabus or its
 *  tests. A paper set per functional group shows its groups under its name. */
export function SectionPapers({ flow, section }: { flow: Flow; section: "syllabus" | "tests" }) {
  const tile = (p: Paper, title: string): TileItem => {
    const tests = testsOf(p, flow);
    const topics = p.subjects.reduce((n, s) => n + s.topics.length, 0);
    return { href: `${paperPath(flow.exam.code, p.key)}/${section}`, title, mark: initials(p.name),
             note: section === "tests" ? short(p.pattern) ?? p.kind : p.kind ?? short(p.pattern),
             meta: section === "tests" ? (tests.length ? plural(tests.length, "test") : "Tests coming soon")
                                       : `${plural(p.subjects.length, "subject")} · ${plural(topics, "topic")}`,
             badge: section === "tests" ? free(tests) : undefined };
  };
  const single = flow.choices.filter((c) => c.papers.length === 1);
  const groups = flow.choices.filter((c) => c.papers.length > 1);
  return (
    <>
      {single.length > 0 && <Tiles big items={single.map((c) => tile(c.papers[0], c.papers[0].name))} />}
      {groups.map((c) => (
        <section key={c.key}>
          <div className="tiles-head"><h2>{c.name}: choose your functional group</h2></div>
          <Tiles items={c.papers.map((p) => tile(p, p.name))} />
        </section>
      ))}
    </>
  );
}

/** Links shown under a page: back up a step, and the other way in. */
export function FlowLinks({ links }: { links: { href: string; label: string; primary?: boolean }[] }) {
  return (
    <div className="sub-actions">
      {links.map((l) => <Link key={l.href} className={`button${l.primary ? "" : " secondary"}`} href={l.href}>{l.label}</Link>)}
    </div>
  );
}
