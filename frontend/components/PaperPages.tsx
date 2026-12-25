/** Pieces of the exam → paper → Syllabus / Tests pages (lib/paperflow.ts). */
import Link from "next/link";
import ExamHead from "@/components/ExamHead";
import { initials, type TileItem, Tiles } from "@/components/ExamNav";
import { MakeMyPaper, Remember } from "@/components/LastVisit";
import type { PublicTest } from "@/lib/api";
import { type Choice, type Crumb, type Flow, type Paper, type Pattern, paperPath, plural, testsOf, trail } from "@/lib/paperflow";

/** The exam's banner with the trail: Exams › exam › paper › … */
export function FlowHead({ flow, paper, extra }: { flow: Flow; paper?: Paper; extra?: Crumb[] }) {
  if (!paper && !extra) return <ExamHead exam={flow.exam} section="exams" backLabel="Exams" back="/exams" />;
  return <ExamHead exam={flow.exam} section="exams" backLabel="Exams" back="/exams" crumbs={trail(flow, paper, extra)} />;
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

/** Step 3: a tile per paper; a paper set per functional group is one tile that leads to the groups. */
export function ChoiceTiles({ flow }: { flow: Flow }) {
  const tile = (c: Choice): TileItem => {
    if (c.papers.length > 1) {
      const n = c.papers.reduce((sum, p) => sum + testsOf(p, flow).length, 0);
      return { href: paperPath(flow.exam.code, c.key), title: c.name, mark: initials(c.name),
               note: `One paper per functional group (${c.papers.length}): choose yours next`, meta: plural(n, "test") };
    }
    const p = c.papers[0];
    const tests = testsOf(p, flow);
    return { href: paperPath(flow.exam.code, p.key), title: p.name, mark: initials(p.name),
             note: short(p.pattern) ?? `${plural(p.subjects.length, "subject")}`, meta: plural(tests.length, "test"), badge: free(tests) };
  };
  return <Tiles big items={flow.choices.map(tile)} />;
}

/** A shared paper's functional groups as tiles. */
export function GroupTiles({ flow, choice }: { flow: Flow; choice: Choice }) {
  return (
    <Tiles items={choice.papers.map((p) => {
      const tests = testsOf(p, flow);
      return { href: paperPath(flow.exam.code, p.key), title: p.name, note: p.kind, mark: initials(p.name),
               meta: tests.length ? plural(tests.length, "test") : "Tests coming soon", badge: free(tests) };
    })} />
  );
}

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

/** A paper's home: its pattern, then the two ways in: Syllabus and Tests. */
export function PaperHub({ flow, paper, tests }: { flow: Flow; paper: Paper; tests: PublicTest[] }) {
  const base = paperPath(flow.exam.code, paper.key);
  const topics = paper.subjects.reduce((n, s) => n + s.topics.length, 0);
  const label = [flow.exam.short_name, paper.head?.name, flow.papers.length > 1 ? paper.name : undefined].filter(Boolean).join(" › ");
  return (
    <>
      <Remember code={flow.exam.code} label={label} href={flow.papers.length > 1 ? base : `/exams/${flow.exam.code}`} />
      <MakeMyPaper label={label} href={flow.papers.length > 1 ? base : `/exams/${flow.exam.code}`} />
      {flow.papers.length > 1 && (
        <div className="sub-head tone-0">
          <span className="tile-mark" aria-hidden>{initials(paper.name)}</span>
          <div>
            <h2>{paper.head ? `${paper.head.name}: ${paper.name}` : paper.name}</h2>
            {paper.kind && <span className="muted small">{paper.kind}</span>}
          </div>
        </div>
      )}
      {paper.pattern && <PatternPills p={paper.pattern} />}
      <Tiles big items={[
        { href: `${base}/syllabus`, art: "syllabus", title: "Syllabus",
          note: "Topic by topic, with the exam pattern on top", meta: `${plural(paper.subjects.length, "subject")} · ${plural(topics, "topic")}` },
        { href: `${base}/tests`, art: "tests", title: "Tests", note: "Previous-year papers, full mocks and chapter-wise tests",
          meta: tests.length ? plural(tests.length, "test") : "Coming soon", badge: free(tests) },
      ]} />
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
