/** Pieces of the exam → paper → Syllabus / Mock tests pages (lib/paperflow.ts). */
import { fullMockNote } from "@/lib/examnotes";
import Link from "next/link";
import ExamHead from "@/components/ExamHead";
import { initials, type TileItem, Tiles } from "@/components/ExamNav";
import { MakeMyPaper, Remember } from "@/components/LastVisit";
import type { PublicTest } from "@/lib/api";
import { type Area, areasOf, chapterIn, type Crumb, examPath, type Flow, kindGroups, KINDS, onlyPaper, type Paper, type Pattern, paperPath, plural, type Section, shortPaper,
  testsOf, trail } from "@/lib/paperflow";

/** The exam's banner with the trail: Mock tests (or Syllabus) › exam › paper › …. */
export function FlowHead({ flow, paper, extra, section = "tests", crumbs }: { flow: Flow; paper?: Paper; extra?: Crumb[]; section?: Section; crumbs?: Crumb[] }) {
  return <ExamHead exam={flow.exam} backLabel={section === "syllabus" ? "Syllabus" : "Mock tests"} back={section === "syllabus" ? "/syllabus" : "/mock-tests"} crumbs={crumbs ?? trail(flow, paper, extra, section)} />;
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

/** An exam's Mock tests page: what to practise. Each kind's page lists its tests paper by paper. */
export function KindTiles({ flow }: { flow: Flow }) {
  const NOTE = { full: fullMockNote(flow.exam.code), chapter: "One topic at a time",
                 pyq: "Real papers with solutions" };
  const items: TileItem[] = (["full", "chapter", "pyq"] as const).flatMap((k) => {
    const tests = flow.tests.filter(KINDS[k].pick);
    if (!tests.length) return [];
    const papers = k === "pyq" ? "" : onlyPaper(flow) ? "" : [...new Set(kindGroups(flow, k).map((g) => shortPaper(g.paper?.head?.name ?? g.name)))].join(", ");
    return [{ href: `/mock-tests/${flow.exam.code}/${k}`, art: k, title: KINDS[k].title, note: papers || NOTE[k],
              meta: plural(tests.length, k === "pyq" ? "paper" : "test"), badge: free(tests) }];
  });
  return items.length ? <Tiles big items={items} /> : <p className="muted">Tests for this exam are being prepared.</p>;
}

/** A tile for each broad topic of a paper that has chapter tests. */
export function AreaTiles({ flow, paper }: { flow: Flow; paper: Paper }) {
  const base = `${paperPath(flow.exam.code, paper.key)}/tests/chapter`;
  const areas = areasOf(paper, testsOf(paper, flow));
  const tiles = (list: Area[]) => <Tiles items={list.map((a) => {
    const chapters = new Set(a.tests.map((t) => chapterIn(a, t))).size;
    return { href: `${base}/${a.key}`, title: a.name, mark: initials(a.name),
             meta: `${plural(a.tests.length, "test")}${chapters > 1 ? ` · ${plural(chapters, "chapter")}` : ""}`,
             badge: free(a.tests) };
  })} />;
  const others = areas.filter((a) => a.other);
  if (!others.length) return tiles(areas);
  return (
    <>
      <div className="tiles-head"><h3>Agricultural Engineering</h3></div>
      {tiles(areas.filter((a) => !a.other))}
      <div className="tiles-head"><h3>Other subjects, from their previous-year papers</h3></div>
      {tiles(others)}
    </>
  );
}

/** The Syllabus menu entry, step 2: the exam's papers, each opening straight to its syllabus. A paper set per
 *  functional group shows its groups under its name. */
export function SectionPapers({ flow }: { flow: Flow }) {
  const tile = (p: Paper, title: string): TileItem => {
    const topics = p.subjects.reduce((n, s) => n + s.topics.length, 0);
    return { href: `${paperPath(flow.exam.code, p.key)}/syllabus`, title, mark: initials(p.name),
             note: p.kind ?? short(p.pattern), meta: `${plural(p.subjects.length, "subject")} · ${plural(topics, "topic")}` };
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
