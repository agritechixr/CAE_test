import { api, type ExaminationDetail, type PublicTest, type Topic } from "@/lib/api";

/** BPSC (advertisement 17 to 21/2026): nothing is cut for a wrong answer, but a question with none of A to E marked loses
 *  1/3 mark. The rule itself is in backend/app/mocktests/paper_rules.py. */
export const BLANK_CUT_EXAM = "BPSC_AE";
const BLANK_CUT = "No cut for a wrong answer; 1/3 mark cut for a question left blank (mark E to skip)";

/** What the public pages need to know about one exam (trimmed on the server). */
export type ExamInfo = {
  code: string;
  short_name: string;
  name: string;
  conducting_body: string | null;
  category: string;
  description?: string | null;
  patterns: { name: string; duration: number; questions: number | null; marks: number | null; marking: string;
              qualifying?: boolean; sections?: { name: string; questions: number; marks: number; duration_minutes?: number }[];
              subjects?: string[] /* subject codes the paper covers */ }[];
  subjects: { name: string; general: boolean; weightage: number | null; topics: string[];
              code?: string; tree?: Topic[] /* topics with their subtopics */; description?: string | null }[];
  docs?: { title: string; url: string }[];
};

function trim(e: ExaminationDetail, category: string): ExamInfo {
  return {
    code: e.code, short_name: e.short_name, name: e.name, conducting_body: e.conducting_body, category,
    description: e.description,
    patterns: e.patterns.map((p) => ({
      name: p.name, duration: p.duration_minutes, questions: p.total_questions,
      marks: p.total_marks != null ? Number(p.total_marks) : null, marking: e.code === BLANK_CUT_EXAM ? BLANK_CUT : p.marking_scheme.name,
      qualifying: Boolean(p.blueprint?.qualifying),
      sections: (p.blueprint?.sections ?? []).map(({ name, questions, marks, duration_minutes }) => ({ name, questions, marks, duration_minutes })),
      subjects: [...new Set([...(p.blueprint?.subject_codes ?? []),
                             ...(p.blueprint?.sections ?? []).flatMap((x) => x.subject_codes ?? [])])],
    })),
    subjects: e.subject_links.map((l) => ({
      name: l.subject.name, general: l.is_general,
      weightage: l.weightage_percent != null ? Number(l.weightage_percent) : null,
      topics: l.subject.topics.map((t) => t.name),
      code: l.subject.code, tree: l.subject.topics, description: l.subject.description,
    })),
    docs: e.syllabus_documents.map((d) => ({ title: d.title, url: d.url })),
  };
}

/** Every exam with its pattern and syllabus, and (when asked) every public test. Null when the API is down. */
export async function loadExams(withTests = true): Promise<{ exams: ExamInfo[]; tests: PublicTest[] } | null> {
  try {
    const [categories, tests] = await Promise.all([api.categories(), withTests ? api.tests() : Promise.resolve([])]);
    const list = categories.flatMap((c) => c.examinations.map((e) => ({ code: e.code, category: c.name })));
    const details = await Promise.all(list.map((e) => api.examination(e.code)));
    return { exams: details.flatMap((d, i) => (d ? [trim(d, list[i].category)] : [])), tests };
  } catch {
    return null;
  }
}

/** One exam (code matched without regard to case) with its tests when asked. Null: no such exam or the API is down. */
export async function loadExam(code: string, withTests = true): Promise<{ exam: ExamInfo; tests: PublicTest[] } | null> {
  try {
    const categories = await api.categories();
    const c = categories.find((x) => x.examinations.some((e) => e.code.toUpperCase() === code.toUpperCase()));
    const found = c?.examinations.find((e) => e.code.toUpperCase() === code.toUpperCase());
    if (!c || !found) return null;
    const [detail, tests] = await Promise.all([api.examination(found.code), withTests ? api.tests(found.code) : Promise.resolve([])]);
    return detail ? { exam: trim(detail, c.name), tests } : null;
  } catch {
    return null;
  }
}

/** Exams in their categories, in the order the API gives them. */
export function byCategory(exams: ExamInfo[]): [string, ExamInfo[]][] {
  const out = new Map<string, ExamInfo[]>();
  for (const e of exams) out.set(e.category, [...(out.get(e.category) ?? []), e]);
  return [...out.entries()];
}

/** The exam named in ?exam=, matched without regard to case. */
export function pickExam(exams: ExamInfo[], code: string | string[] | undefined): string | null {
  const c = (Array.isArray(code) ? code[0] : code)?.toUpperCase();
  return exams.find((e) => e.code.toUpperCase() === c)?.code ?? null;
}
