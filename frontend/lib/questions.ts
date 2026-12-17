// Admin question bank and catalogue calls (browser side, through the /api proxy).
import type { FixRequest, FixResult } from "@/lib/tests";
import { ApiError, call, errorMessage } from "@/lib/auth";

export type QuestionType = "MCQ" | "MSQ" | "NAT";
export type Difficulty = "easy" | "moderate" | "difficult";
export type QuestionStatus = "draft" | "in_review" | "published" | "archived";
export type Source = "original" | "previous_year" | "ai_generated";

export const SOURCE_LABEL: Record<Source, string> = {
  original: "Original",
  previous_year: "Previous-year",
  ai_generated: "AI-generated",
};

export type Option = { content: string; is_correct: boolean };

export type QuestionInput = {
  type: QuestionType;
  stem: string;
  options: Option[];
  nat_answer_min: string | null;
  nat_answer_max: string | null;
  nat_unit: string | null;
  solution: string | null;
  difficulty: Difficulty;
  /** Theory (false) or numerical, needing a calculation (true); null: detected from the question. NAT is always numerical. */
  is_numerical?: boolean | null;
  default_marks: string;
  subject_id: number;
  topic_id: number | null;
  exam_codes: string[];
  source: Source;
  pyq_exam_code: string | null;
  pyq_year: number | null;
  pyq_reference: string | null;
  /** Readable question ID such as AG-SWCE-0001; left empty, the next free one is given. Fixed once created. */
  code?: string | null;
  source_document_id: string | null;
  source_page: number | null;
  change_note?: string | null;
};

export type QuestionSummary = {
  public_id: string;
  code: string;
  type: QuestionType;
  stem: string;
  difficulty: Difficulty;
  is_numerical: boolean;
  status: QuestionStatus;
  source: Source;
  subject_id: number;
  subject_name: string;
  topic_id: number | null;
  topic_name: string | null;
  exam_codes: string[];
  version: number;
  updated_at: string;
  /** An admin checked it on the Check questions screen (cleared when it is edited elsewhere). */
  checked_at?: string | null;
};

export type Question = QuestionSummary & {
  options: (Option & { position: number })[];
  nat_answer_min: string | null;
  nat_answer_max: string | null;
  nat_unit: string | null;
  solution: string | null;
  default_marks: string;
  pyq_exam_code: string | null;
  pyq_year: number | null;
  pyq_reference: string | null;
  review_note: string | null;
  source_document_id: string | null;
  source_document_title: string | null;
  source_page: number | null;
  published_at: string | null;
  created_at: string;
  warnings: string[];
};

export type QuestionPage = {
  items: QuestionSummary[];
  total: number;
  page: number;
  page_size: number;
  status_counts: Record<QuestionStatus, number>;
  /** Of the questions matching the other filters: how many are checked, and how many there are. */
  checked: number;
  matching: number;
};

export type Revision = { version: number; change_note: string | null; created_at: string; snapshot: Record<string, unknown> };

export type TopicNode = { id: number; code: string; name: string; question_count: number; subtopics: TopicNode[] };
export type SubjectAdmin = {
  id: number;
  code: string;
  name: string;
  description: string | null;
  question_count: number;
  topics: TopicNode[];
};
export type ExamAdmin = {
  code: string;
  name: string;
  short_name: string;
  conducting_body: string | null;
  description: string | null;
  category_code: string | null;
  is_active: boolean;
  admin_edited: boolean;
  question_count: number;
  subjects: { subject_code: string; subject_name: string; is_general: boolean }[];
};

export type ImportResult = {
  file_name: string;
  rows: number;
  valid: number;
  errors: { row: number; messages: string[] }[];
  warnings: { row: number; messages: string[] }[];
  created: number;
  dry_run: boolean;
};

export type StatusAction = "submit" | "publish" | "reject" | "archive" | "restore";

const json = (method: string, body: unknown): RequestInit => ({ method, body: JSON.stringify(body) });

/** multipart upload: the browser sets the content-type with its boundary. */
export async function upload<T>(path: string, file: File): Promise<T> {
  const form = new FormData();
  form.append("file", file);
  const res = await fetch(`/api/v1${path}`, { method: "POST", body: form, credentials: "same-origin" });
  const data = await res.json().catch(() => ({}));
  if (!res.ok) throw new ApiError(errorMessage(data.detail), res.status);
  return data as T;
}

export const questions = {
  list: (params: Record<string, string | number | undefined>) => {
    const qs = new URLSearchParams();
    for (const [k, v] of Object.entries(params)) if (v !== undefined && v !== "") qs.set(k, String(v));
    return call<QuestionPage>(`/admin/questions?${qs}`);
  },
  get: (id: string) => call<Question>(`/admin/questions/${id}`),
  create: (body: QuestionInput) => call<Question>("/admin/questions", json("POST", body)),
  update: (id: string, body: QuestionInput) => call<Question>(`/admin/questions/${id}`, json("PUT", body)),
  changeStatus: (id: string, action: StatusAction, note?: string) =>
    call<Question>(`/admin/questions/${id}/status`, json("POST", { action, note: note ?? null })),
  revisions: (id: string) => call<Revision[]>(`/admin/questions/${id}/revisions`),
  /** Mark as checked (answer, options and solution are right), or undo. */
  check: (id: string, checked = true) => call<Question>(`/admin/questions/${id}/check`, json("POST", { checked })),
  /** Correct it: republished, copied into every test that uses it (attempts re-marked), counted as checked. */
  fix: (id: string, body: FixRequest) => call<FixResult>(`/admin/questions/${id}/fix`, json("POST", body)),
  uploadImage: (file: File, alt: string) =>
    upload<{ url: string; markdown: string }>(`/admin/media?alt=${encodeURIComponent(alt)}`, file),
  importFile: (file: File, dryRun: boolean) =>
    upload<ImportResult>(`/admin/questions-import?dry_run=${dryRun}`, file),
  /** Questions in the JSON exchange format (the document review screen sends these). */
  importJson: (fileName: string, items: Record<string, unknown>[], dryRun: boolean) =>
    call<ImportResult>(`/admin/questions-import/json?dry_run=${dryRun}`,
      json("POST", { file_name: fileName, questions: items })),
};

export const catalog = {
  exams: () => call<ExamAdmin[]>("/admin/catalog/examinations"),
  createExam: (body: { code: string; name: string; short_name: string; category_code: string; conducting_body?: string; description?: string }) =>
    call<ExamAdmin>("/admin/catalog/examinations", json("POST", body)),
  updateExam: (code: string, body: Partial<Pick<ExamAdmin, "name" | "short_name" | "description" | "is_active" | "conducting_body">>) =>
    call<ExamAdmin>(`/admin/catalog/examinations/${code}`, json("PATCH", body)),
  setExamSubjects: (code: string, subjects: { subject_code: string; is_general: boolean }[]) =>
    call<ExamAdmin>(`/admin/catalog/examinations/${code}/subjects`, json("PUT", subjects)),
  subjects: () => call<SubjectAdmin[]>("/admin/catalog/subjects"),
  createSubject: (body: { code: string; name: string; description?: string }) =>
    call<SubjectAdmin>("/admin/catalog/subjects", json("POST", body)),
  updateSubject: (code: string, body: { name?: string; description?: string | null }) =>
    call<SubjectAdmin>(`/admin/catalog/subjects/${code}`, json("PATCH", body)),
  addTopic: (subjectCode: string, name: string, parentId: number | null) =>
    call<SubjectAdmin>(`/admin/catalog/subjects/${subjectCode}/topics`, json("POST", { name, parent_id: parentId })),
  renameTopic: (id: number, name: string) => call<SubjectAdmin>(`/admin/catalog/topics/${id}`, json("PATCH", { name })),
  deleteTopic: (id: number) => call<SubjectAdmin>(`/admin/catalog/topics/${id}`, { method: "DELETE" }),
};

export const STATUS_LABEL: Record<QuestionStatus, string> = {
  draft: "Draft",
  in_review: "In review",
  published: "Published",
  archived: "Archived",
};

/** Topics and subtopics as one list for a <select>. */
export function flattenTopics(topics: TopicNode[]): { id: number; label: string }[] {
  return topics.flatMap((t) => [
    { id: t.id, label: t.name },
    ...t.subtopics.map((s) => ({ id: s.id, label: `— ${s.name}` })),
  ]);
}
