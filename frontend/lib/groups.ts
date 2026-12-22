import { slugify } from "@/components/ExamNav";
import type { PublicTest } from "@/lib/api";
import type { ExamInfo } from "@/lib/examinfo";

/** One functional group of an exam that sets a separate paper per group (ICAR T-3/T-4 Mains). */
export type ExamGroup = {
  key: string;      // for ?g=
  name: string;     // "Agricultural Engineering"
  kind: string;     // "Workshop Staff"
  pattern: string;  // its paper: "Mains (Paper II) - Workshop Staff (Agricultural Engineering)"
  subject?: string; // its syllabus subject, when there is one
};

/** The exam's functional groups: two or more papers named "<paper> - <group>" with the same paper name. */
export function examGroups(exam: Pick<ExamInfo, "patterns" | "subjects">): ExamGroup[] {
  const byHead = new Map<string, string[]>();
  for (const p of exam.patterns) {
    const i = p.name.indexOf(" - ");
    if (i > 0) byHead.set(p.name.slice(0, i), [...(byHead.get(p.name.slice(0, i)) ?? []), p.name]);
  }
  const names = [...byHead.values()].find((list) => list.length > 1) ?? [];
  return names.map((pattern) => {
    const full = pattern.slice(pattern.indexOf(" - ") + 3);
    const m = full.match(/^(.*?)\s*\(([^)]+)\)$/);
    const name = m ? m[2] : full;
    return { key: slugify(name), name, kind: m ? m[1] : "", pattern,
             subject: exam.subjects.find((s) => !s.general && s.name.startsWith(full))?.name };
  });
}

/** Whether a test is only for some other group (a paper or subject of another group). */
function otherGroup(t: PublicTest, g: ExamGroup, groups: ExamGroup[]) {
  if (t.pattern === g.pattern || (g.subject && t.subject === g.subject)) return false;
  return groups.some((o) => o !== g && (t.pattern === o.pattern || (o.subject && t.subject === o.subject)));
}

/** A group's own tests: its paper and subject only (not the common ones). */
export const ownTests = (tests: PublicTest[], g: ExamGroup) =>
  tests.filter((t) => t.pattern === g.pattern || (g.subject && t.subject === g.subject));

/** What a candidate of group `g` can take: the common tests (Prelims, general subjects) and the group's own. */
export const testsForGroup = (tests: PublicTest[], g: ExamGroup, groups: ExamGroup[]) =>
  tests.filter((t) => !otherGroup(t, g, groups));

/** The group named in ?g=, if the exam has groups. */
export function pickGroup(groups: ExamGroup[], g: string | string[] | undefined): ExamGroup | undefined {
  const key = Array.isArray(g) ? g[0] : g;
  return key ? groups.find((x) => x.key === key) : undefined;
}

/** "?g=<key>" for links that keep the chosen group, or "". */
export const groupQuery = (g?: ExamGroup) => (g ? `?g=${encodeURIComponent(g.key)}` : "");
