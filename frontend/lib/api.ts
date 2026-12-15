// Server components call the API over the internal Docker network when
// API_INTERNAL_URL is set; browsers use NEXT_PUBLIC_API_URL.
const API_URL =
  process.env.API_INTERNAL_URL ?? process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export type Topic = { id: number; code: string; name: string; subtopics: Topic[] };
export type Subject = { id: number; code: string; name: string; description: string | null; topics: Topic[] };

export type ExaminationSummary = {
  code: string;
  name: string;
  short_name: string;
  conducting_body: string | null;
  description: string | null;
};

export type ExamCategory = {
  code: string;
  name: string;
  description: string | null;
  examinations: ExaminationSummary[];
};

export type ExamPattern = {
  name: string;
  effective_from_year: number;
  duration_minutes: number;
  total_questions: number | null;
  total_marks: string | null;
  is_verified: boolean;
  source_note: string | null;
  blueprint: {
    separately_timed?: boolean;
    qualifying?: boolean;
    contents?: string[];
    sections?: { name: string; questions: number; marks: number; duration_minutes?: number }[];
  };
  marking_scheme: { code: string; name: string; rules: Record<string, Record<string, string>> };
};

export type SyllabusDocument = { year: number; title: string; url: string };

export type ExaminationDetail = ExaminationSummary & {
  category: { code: string; name: string } | null;
  patterns: ExamPattern[];
  subject_links: { weightage_percent: string | null; is_general: boolean; subject: Subject }[];
  syllabus_documents: SyllabusDocument[];
};

async function get<T>(path: string): Promise<T | null> {
  const res = await fetch(`${API_URL}/api/v1${path}`, { cache: "no-store" });
  if (res.status === 404) return null;
  if (!res.ok) throw new Error(`API ${path} failed: ${res.status}`);
  return res.json() as Promise<T>;
}

export const api = {
  examinations: () => get<ExaminationSummary[]>("/examinations").then((r) => r ?? []),
  categories: () => get<ExamCategory[]>("/exam-categories").then((r) => r ?? []),
  examination: (code: string) => get<ExaminationDetail>(`/examinations/${encodeURIComponent(code)}`),
};
