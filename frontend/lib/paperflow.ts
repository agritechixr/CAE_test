/**
 * The same path through every exam: exam → paper (→ functional group, where a paper is set per group) → Syllabus or
 * Tests → PYQ / full mocks / chapter-wise (by broad topic).
 *
 * Papers come from the exam's patterns. Papers named "<paper> - <group>" with the same <paper> (ICAR T-3/T-4 Mains,
 * one per functional group) are one step with a group to choose. Subjects that no paper covers become a "General
 * subjects" paper. A test belongs to the paper of its pattern, else to every paper that covers its subject.
 */
import { notFound } from "next/navigation";
import { initials, slugify } from "@/components/ExamNav";
import type { PublicTest, Topic } from "@/lib/api";
import { inOrder, partOf } from "@/lib/chapters";
import { type ExamInfo, loadExam } from "@/lib/examinfo";

export type Subj = ExamInfo["subjects"][number];
export type Pattern = ExamInfo["patterns"][number];

export type Paper = {
  key: string;
  name: string;   // shown as the paper's title: "Prelims (Paper I)", "Agriculture"
  head?: { key: string; name: string }; // the shared paper of a group's paper: "Mains (Paper II)"
  kind?: string;  // the group's kind: "Field/Farm and Laboratory Technician"
  pattern?: Pattern;
  subjects: Subj[];
};

/** One tile of the paper step: a paper, or a shared paper whose groups are chosen next. */
export type Choice = { key: string; name: string; papers: Paper[] };

export type Flow = { exam: ExamInfo; tests: PublicTest[]; papers: Paper[]; choices: Choice[] };

export function papersOf(exam: ExamInfo): { papers: Paper[]; choices: Choice[] } {
  const heads = new Map<string, number>();
  for (const p of exam.patterns) {
    const i = p.name.indexOf(" - ");
    if (i > 0) heads.set(p.name.slice(0, i), (heads.get(p.name.slice(0, i)) ?? 0) + 1);
  }
  const byCode = new Map(exam.subjects.map((s) => [s.code, s]));
  const used = new Set<string>();
  const papers: Paper[] = exam.patterns.map((p) => {
    let subjects = (p.subjects ?? []).map((c) => byCode.get(c)).filter((s): s is Subj => Boolean(s));
    if (subjects.length === 0 && exam.patterns.length === 1) subjects = exam.subjects;
    subjects.forEach((s) => used.add(s.name));
    const i = p.name.indexOf(" - ");
    const head = i > 0 ? p.name.slice(0, i) : "";
    if (head && (heads.get(head) ?? 0) > 1) {
      const full = p.name.slice(i + 3);
      const m = full.match(/^(.*?)\s*\(([^)]+)\)$/);
      const group = m ? m[2] : full;
      return { key: slugify(`${head} ${group}`), name: group, kind: m ? m[1] : undefined,
               head: { key: slugify(head), name: head }, pattern: p, subjects };
    }
    return { key: slugify(p.name), name: p.name, pattern: p, subjects };
  });
  if (papers.length === 1 && !papers[0].head) papers[0].key = "paper"; // one paper: /exams/GATE_AG/paper/...
  const rest = exam.subjects.filter((s) => !used.has(s.name));
  if (rest.length) papers.push({ key: papers.length ? "general" : "syllabus", name: papers.length ? "General subjects" : "Syllabus", subjects: rest });

  const choices: Choice[] = [];
  for (const p of papers) {
    if (p.head) {
      const c = choices.find((x) => x.key === p.head!.key);
      if (c) c.papers.push(p); else choices.push({ key: p.head.key, name: p.head.name, papers: [p] });
    } else choices.push({ key: p.key, name: p.name, papers: [p] });
  }
  return { papers, choices };
}

/** Is the test set on this paper's pattern? Older tests carry the longer name: "Mains Paper 1: General Hindi and …". */
const onPattern = (t: PublicTest, p: Paper) =>
  Boolean(t.pattern && p.pattern && (t.pattern === p.pattern.name || t.pattern.startsWith(`${p.pattern.name}:`)));

/** The tests of one paper. */
export function testsOf(paper: Paper, flow: Pick<Flow, "tests" | "papers">): PublicTest[] {
  const covered = new Set(flow.papers.flatMap((p) => p.subjects.map((s) => s.name)));
  const mine = new Set(paper.subjects.map((s) => s.name));
  return flow.tests.filter((t) => {
    if (flow.papers.some((p) => onPattern(t, p))) return onPattern(t, paper);
    if (t.subject && covered.has(t.subject)) return mine.has(t.subject);
    return true; // tied to no paper: shown with every paper
  });
}

/** One heading of an exam's list of tests of one kind: "Paper 1", "General Hindi", "Mains (Paper II): Agriculture". */
export type PaperGroup = { key: string; name: string; note?: string; paper?: Paper; tests: PublicTest[]; href?: string };

/** An exam's tests of one kind under its papers, each test once. The subjects no paper covers (BPSC's General Hindi
 *  and General Knowledge) stand on their own; tests tied to no paper come last. */
export function byPaper(flow: Flow, tests: PublicTest[]): PaperGroup[] {
  const left = new Set(tests);
  const groups: PaperGroup[] = [];
  const take = (g: Omit<PaperGroup, "tests">, mine: (t: PublicTest) => boolean) => {
    const own = [...left].filter(mine);
    own.forEach((t) => left.delete(t));
    if (own.length) groups.push({ ...g, tests: own });
  };
  for (const p of flow.papers) {
    if (p.pattern) {
      take({ key: p.key, paper: p, note: p.kind, name: p.head ? `${p.head.name}: ${p.name}` : p.name },
           (t) => onPattern(t, p) || (!t.pattern && p.subjects.some((s) => s.name === t.subject)));
    } else for (const s of p.subjects) take({ key: slugify(s.name), name: shortPaper(s.name), paper: p }, (t) => t.subject === s.name);
  }
  take({ key: "all", name: groups.length ? "Other tests" : flow.exam.short_name }, () => true);
  return groups;
}

export async function loadFlow(code: string): Promise<Flow> {
  const data = await loadExam(code);
  if (!data) notFound();
  return { ...data, ...papersOf(data.exam) };
}

/** The flow and the paper named in the address (404 if there is none). */
export async function loadPaper(code: string, key: string) {
  const flow = await loadFlow(code);
  const paper = flow.papers.find((p) => p.key === key);
  if (!paper) notFound();
  return { flow, paper, tests: testsOf(paper, flow) };
}

// ---------- addresses and the breadcrumb ----------

export const examPath = (code: string) => `/exams/${code}`;
export const paperPath = (code: string, key: string) => `/exams/${code}/${key}`;
export const onlyPaper = (flow: Pick<Flow, "papers">) => flow.papers.length === 1;

/** Syllabus and Mock tests are separate: each exam has /syllabus/CODE and /mock-tests/CODE, each paper …/syllabus and …/tests. */
export type Section = "syllabus" | "tests";
export const sectionExamPath = (code: string, section: Section) => section === "syllabus" ? `/syllabus/${code}` : `/mock-tests/${code}`;
export const sectionPaperPath = (code: string, key: string, section: Section) => `${paperPath(code, key)}/${section}`;

export type Crumb = { label: string; href?: string };

/** Exam › paper (› group) › …extra, for ExamHead (which adds "Exams" in front). The last crumb is not a link. */
export function trail(flow: Flow, paper?: Paper, extra: Crumb[] = [], section: Section = "tests"): Crumb[] {
  const code = flow.exam.code;
  const items: Crumb[] = [{ label: flow.exam.short_name, href: sectionExamPath(code, section) }];
  if (paper && !onlyPaper(flow)) {
    if (paper.head) items.push({ label: paper.head.name, href: sectionExamPath(code, section) });
    items.push({ label: paper.name, href: sectionPaperPath(code, paper.key, section) });
    // the paper's crumb already opens its syllabus or tests, so a "Syllabus" / "Tests" crumb would repeat it
    extra = extra.filter((c) => c.label !== (section === "syllabus" ? "Syllabus" : "Tests"));
  }
  items.push(...extra);
  const last = items[items.length - 1];
  items[items.length - 1] = { label: last.label };
  return items;
}

// ---------- broad topics of a paper's chapter tests ----------

/** `other`: another subject of an exam that sets one paper per subject (ICAR PG Horticulture, Agronomy, …). */
export type Area = { key: string; name: string; topic?: Topic; subject?: Subj; other?: boolean; tests: PublicTest[] };

const names = (t: Topic): string[] => [t.name, ...t.subtopics.flatMap(names)];

/** One subject's paper: its broad topics; a paper of several subjects: its subjects. */
const byTopic = (paper: Paper) => paper.subjects.length === 1 && (paper.subjects[0].tree?.length ?? 0) > 1;

/** The paper's broad topics in syllabus order, each with its chapter tests; tests that fit none go last. */
export function areasOf(paper: Paper, tests: PublicTest[]): Area[] {
  const chapter = tests.filter((t) => t.kind === "topic_wise" || t.kind === "subject_wise");
  const areas: Area[] = byTopic(paper)
    ? paper.subjects[0].tree!.map((t) => ({ key: slugify(t.name), name: t.name, topic: t, tests: [] }))
    : paper.subjects.map((s) => ({ key: slugify(s.name), name: s.name, subject: s, tests: [] }));
  // A Hindi name has no Latin letters to make an address from, so such topics are numbered: topic-1, topic-2, …
  areas.forEach((x, i) => { if (areas.some((y, j) => y.key === x.key && (j < i || y.key === "x"))) x.key = `topic-${i + 1}`; });
  const other: Area = { key: "mixed", name: "Mixed practice", tests: [] };
  const papers = new Map<string, Area>();
  for (const t of chapter) {
    if (t.paper) {
      const p = papers.get(t.paper) ?? { key: `subject-${slugify(t.paper)}`, name: t.paper, other: true, tests: [] };
      p.tests.push(t);
      papers.set(t.paper, p);
      continue;
    }
    const a = areas.find((x) => x.topic ? Boolean(t.topic && names(x.topic).includes(t.topic)) : x.subject!.name === t.subject);
    (a ?? other).tests.push(t);
  }
  return [...areas, other, ...[...papers.values()].sort((a, b) => a.name.localeCompare(b.name)).map((a) => ({ ...a, tests: a.tests.sort(inOrder) }))].filter((a) => a.tests.length > 0);
}

/** Within a broad topic: the chapter a test is on. */
export const chapterIn = (a: Area, t: PublicTest) => a.other ? partOf(t.title) :
  (a.topic ? (t.topic && t.topic !== a.topic.name ? t.topic : a.topic.name) : t.topic) ?? t.subject ?? "Mixed practice";

/** Where a syllabus topic's or subject's tests are, if it has any. */
export function practiceKey(areas: Area[], topicOrSubject: string): string | null {
  const key = slugify(topicOrSubject);
  return (areas.find((a) => a.name === topicOrSubject) ?? areas.find((a) => a.key === key))?.key ?? null;
}

/** The three kinds of test, as their pages name them. */
export const KINDS = {
  full: { title: "Full mock tests", pick: (t: PublicTest) => t.kind === "full_length" },
  chapter: { title: "Chapter-wise tests", pick: (t: PublicTest) => t.kind === "topic_wise" || t.kind === "subject_wise" },
  pyq: { title: "Previous-year papers (PYQ)", pick: (t: PublicTest) => t.kind === "previous_year" },
} as const;

export type Kind = keyof typeof KINDS;

/** A paper's short name, on its square and in the trail: "Agricultural Engineering Paper 1" -> "Paper 1". */
export const shortPaper = (name: string) =>
  name.replace(/^Agricultural Engineering (Paper \d)$/, "$1").replace(/^(Mains Paper \d): .*$/, "$1")
    .replace(/^Mains \(Paper II\): /, "Mains: ").replace(/ \((BPSC|RPSC|UPPSC|UPSSSC|MPESB|NSC|OICL)[^)]*\)$/, "").replace(/^Assistant Agriculture Engineer competitive examination$/, "Agricultural Engineering").replace(/^General Knowledge$/, "General Knowledge (GS)");

/** The letters on a paper's square: "P1", "P2", "हि", "GS", else its initials. */
export const paperMark = (name: string) => {
  const n = name.match(/Paper (\d)$/);
  return n ? `P${n[1]}` : /^Prelims/.test(name) ? "Pre" : /Hindi/.test(name) ? "हि" : /\(GS\)/.test(name) ? "GS" : initials(name.replace(/^Mains: /, ""));
};

/** An exam's tests of one kind, a group for each paper: the squares of its Full mocks, Chapter-wise and Previous-year
 *  pages, the same way for every exam. Previous-year papers set per subject (ICAR PG) are grouped by subject. */
export function kindGroups(flow: Flow, kind: Kind): PaperGroup[] {
  const tests = flow.tests.filter(KINDS[kind].pick);
  if (kind === "pyq") {
    const names = [...new Set(tests.map((t) => t.paper ?? ""))];
    if (names.length > 1) {
      return names.sort((a, b) => Number(b === "Agricultural Engineering") - Number(a === "Agricultural Engineering") || a.localeCompare(b))
        .map((n) => ({ key: slugify(n || "other"), name: n || "Other papers", tests: tests.filter((t) => (t.paper ?? "") === n) }));
    }
  }
  if (kind !== "chapter") return byPaper(flow, tests);
  return flow.papers.flatMap((p): PaperGroup[] => {
    const areas = areasOf(p, testsOf(p, flow));
    const href = `${paperPath(flow.exam.code, p.key)}/tests/chapter`;
    if (!p.pattern && areas.every((a) => a.subject)) { // General Hindi, General Knowledge: a square each
      return areas.map((a) => ({ key: a.key, name: shortPaper(a.name), paper: p, tests: a.tests, href: `${href}/${a.key}` }));
    }
    const own = areas.flatMap((a) => a.tests);
    return own.length ? [{ key: p.key, name: p.head ? `${p.head.name}: ${p.name}` : p.name, note: p.kind, paper: p, tests: own, href }] : [];
  });
}

/** Where a kind's page, or one paper on it, is. */
export const kindPath = (code: string, kind: Kind, group?: string) => `/mock-tests/${code}/${kind}${group ? `/${group}` : ""}`;

/** The trail of a paper's chapter pages: exam › Chapter-wise tests › paper › topic. */
export function chapterTrail(flow: Flow, paper: Paper, area?: string): Crumb[] {
  const code = flow.exam.code;
  const href = `${paperPath(code, paper.key)}/tests/chapter`;
  const one = onlyPaper(flow);
  const items: Crumb[] = [{ label: flow.exam.short_name, href: sectionExamPath(code, "tests") },
                          { label: KINDS.chapter.title, href: one ? href : kindPath(code, "chapter") }];
  if (!one && paper.pattern) items.push({ label: shortPaper(paper.head ? `${paper.head.name}: ${paper.name}` : paper.name), href });
  if (area) items.push({ label: shortPaper(area) });
  items[items.length - 1] = { label: items[items.length - 1].label };
  return items;
}

export const plural = (n: number, one: string, many = `${one}s`) => `${n} ${n === 1 ? one : many}`;

// ---------- old addresses (/mock-tests/CODE..., /syllabus/CODE..., /papers/CODE) ----------

/** Where an old exam address now lives: the paper it named (by ?g= group or subject), else the only paper, else the
 *  exam's paper choice. */
export async function legacyTarget(code: string, opts: { g?: string | string[]; subject?: string;
                                                         section?: "tests" | "pyq" | "full" | "chapter" | "syllabus" } = {}) {
  const flow = await loadFlow(code);
  const g = Array.isArray(opts.g) ? opts.g[0] : opts.g;
  const paper = (g && flow.papers.find((p) => p.head && slugify(p.name) === g))
    || (opts.subject && flow.papers.find((p) => p.subjects.some((s) => slugify(s.name) === opts.subject)))
    || (onlyPaper(flow) ? flow.papers[0] : undefined);
  if (!paper) return examPath(flow.exam.code);
  const base = paperPath(flow.exam.code, paper.key);
  const s = opts.section;
  if (!s) return onlyPaper(flow) ? examPath(flow.exam.code) : base;
  return s === "syllabus" ? `${base}/syllabus` : s === "tests" ? `${base}/tests` : `${base}/tests/${s}`;
}
