import type { PublicReview } from "@/lib/insights";
// Server components call the API over the internal Docker network when
// API_INTERNAL_URL is set; browsers use NEXT_PUBLIC_API_URL.
export const API_URL =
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
    sections?: { name: string; questions: number; marks: number; duration_minutes?: number; subject_codes?: string[] }[];
    subject_codes?: string[];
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

/** A published test as the home page lists it (no sign-in needed). */
export type PublicTest = {
  slug: string;
  title: string;
  exam_code: string;
  exam_name: string;
  kind: "full_length" | "subject_wise" | "topic_wise" | "previous_year";
  /** Every question is also in Hindi (Hindi medium). */
  hindi?: boolean;
  is_free: boolean;
  duration_minutes: number;
  question_count: number;
  total_marks: string;
  pyq_year: number | null;
  /** Which paper of the exam (previous-year tests), e.g. "Agronomy" for ICAR PG. */
  paper?: string | null;
  /** Which paper of the exam's pattern the test is for (full mocks, unit tests). */
  pattern?: string | null;
  subject: string | null;
  topic: string | null;
  demo: { slug: string; title: string; question_count: number; duration_minutes: number } | null;
  unlock_with: { slug: string; title: string; price_paise: number; is_free: boolean }[];
};

/** A pack (test series) as the public catalogue shows it. */
export type PublicPack = {
  slug: string;
  title: string;
  exam_code: string;
  exam_name: string;
  description: string | null;
  price_paise: number;
  validity_days: number;
  is_free: boolean;
  test_count: number;
  contents?: { previous_year?: number; full_length?: number; chapter?: number };
  open_contents?: { previous_year?: number; full_length?: number; chapter?: number };
  coming?: number;
  offer_code?: string | null;
  offer_price_paise?: number | null;
};

export type LaunchOffer = {
  code: string; percent: number | null; discount_paise: number | null;
  left: number | null; total: number | null; valid_until: string | null;
};

/** Free for the first students: every paid pack opens at sign-up while places are left. */
export type EarlyOffer = { total: number; left: number };

export type PublicNotice = {
  id: number; title: string; url: string; exam_code: string | null; source: string; published_on: string | null;
};

async function get<T>(path: string): Promise<T | null> {
  const res = await fetch(`${API_URL}/api/v1${path}`, { cache: "no-store" });
  if (res.status === 404) return null;
  if (!res.ok) throw new Error(`API ${path} failed: ${res.status}`);
  return res.json() as Promise<T>;
}

import type { PublicNews } from "@/lib/news";
import type { PublicPaper } from "@/lib/research";

export const api = {
  examinations: () => get<ExaminationSummary[]>("/examinations").then((r) => r ?? []),
  categories: () => get<ExamCategory[]>("/exam-categories").then((r) => r ?? []),
  examination: (code: string) => get<ExaminationDetail>(`/examinations/${encodeURIComponent(code)}`),
  tests: (exam?: string) => get<PublicTest[]>(`/catalog/tests${exam ? `?exam=${encodeURIComponent(exam)}` : ""}`).then((r) => r ?? []),
  packs: () => get<PublicPack[]>("/series").then((r) => r ?? []),
  offer: () => get<LaunchOffer | null>("/offer"),
  earlyOffer: () => get<EarlyOffer | null>("/early-offer"),
  notices: () => get<PublicNotice[]>("/notices").then((r) => r ?? []),
  allNotices: (exam?: string) => get<PublicNotice[]>(`/notices/all${exam ? `?exam=${encodeURIComponent(exam)}` : ""}`).then((r) => r ?? []),
  notice: (id: number) => get<PublicNotice>(`/notices/${id}`),
  researchFeatured: () => get<PublicPaper[]>("/research/featured?limit=6").then((r) => r ?? []),
  latestNews: () => get<PublicNews[]>("/current-affairs/latest?limit=5").then((r) => r ?? []),
  reviews: () => get<PublicReview[]>("/reviews").then((r) => r ?? []),
};
