// Mock tests: admin building, student taking, results and performance.
import { call } from "@/lib/auth";
import type { QuestionType } from "@/lib/questions";
import type { IconName } from "@/components/Icon";

export type TestKind = "full_length" | "subject_wise" | "topic_wise" | "previous_year";
export type TestStatus = "draft" | "published" | "archived";
export type AttemptStatus = "in_progress" | "submitted" | "auto_submitted";

/** The test types, in the order of the tabs. */
/** The tabs students see, in this order. Subject and topic tests are one tab: chapter-wise tests, grouped by area. */
export const TEST_TYPES: { kind: TestKind; label: string; icon: IconName; blurb: string }[] = [
  { kind: "previous_year", label: "Previous-year papers", icon: "scroll", blurb: "Actual papers of past years" },
  { kind: "full_length", label: "Full-length mocks", icon: "file", blurb: "The whole paper, on the real pattern and time" },
  { kind: "topic_wise", label: "Chapter-wise tests", icon: "target", blurb: "One chapter at a time, grouped by area" },
];

/** The tab a test is listed under: subject tests go with the chapter-wise (topic) tests. */
export const tabOf = (kind: TestKind): TestKind => (kind === "subject_wise" ? "topic_wise" : kind);

export const KIND_LABEL: Record<TestKind, string> = {
  full_length: "Full-length",
  subject_wise: "Subject test",
  topic_wise: "Topic test",
  previous_year: "Previous-year paper",
};

// ---------------- admin ----------------

export type TestDetails = {
  title: string;
  exam_code: string;
  kind: TestKind;
  pattern_id: number | null;
  subject_code: string | null;
  topic_id: number | null;
  pyq_year: number | null;
  paper?: string | null;
  duration_minutes: number;
  instructions: string | null;
  is_free: boolean;
  release_at: string | null;
  answer_key_release_at: string | null;
};

export type AdminTestSummary = {
  id: number;
  slug: string;
  title: string;
  exam_code: string;
  exam_name: string;
  kind: TestKind;
  status: TestStatus;
  is_free: boolean;
  duration_minutes: number;
  question_count: number;
  total_marks: string;
  attempt_count: number;
  release_at: string | null;
  answer_key_release_at: string | null;
  updated_at: string;
  demo_of_id: number | null; // this test is the free demo of that one
  demo_id: number | null; // this test's free demo
};

export type AdminTestQuestion = {
  question_id: string;
  code: string;
  type: QuestionType;
  stem: string;
  subject_name: string;
  topic_name: string | null;
  question_status: string;
  is_numerical: boolean;
  marks: string;
  negative_marks_override: string | null;
};

export type AdminSection = {
  name: string;
  marking_scheme_code: string;
  marking_scheme_name: string;
  questions: AdminTestQuestion[];
  total_marks: string;
};

export type AdminTest = AdminTestSummary & {
  pattern_id: number | null;
  subject_code: string | null;
  topic_id: number | null;
  pyq_year: number | null;
  paper?: string | null;
  instructions: string | null;
  published_at: string | null;
  sections: AdminSection[];
  warnings: string[];
};

export type GenerateRequest = {
  exam_code: string;
  kind: TestKind;
  pattern_id?: number | null;
  subject_code?: string | null;
  topic_id?: number | null;
  pyq_year?: number | null;
  /** Previous-year tests of an exam with several papers a year (ICAR PG: one per subject). */
  paper?: string | null;
  question_count?: number | null;
  duration_minutes?: number | null;
  title?: string | null;
  /** Default true: any exam's questions, matched by syllabus. False: only questions tagged for this exam. */
  whole_bank?: boolean;
  question_types?: QuestionType[] | null;
  avoid_series_id?: number | null;
  /** Share of numerical (calculation) questions, 0-100. Not given: the pattern's share. */
  numerical_percent?: number | null;
  /** With no numerical_percent: false allows any theory/numerical mix even if the pattern sets one. */
  use_pattern_mix?: boolean;
  /** Full-length tests: give each weighted subject its share of the section (default true). */
  use_weightage?: boolean;
  difficulty_mix?: { easy?: number; medium?: number; hard?: number } | null; // percentages adding up to 100
  /** Subject code -> % of the paper's marks, instead of the exam's weightage. */
  weightage?: Record<string, number> | null;
};

export type SectionsRequest = {
  sections: {
    name: string;
    marking_scheme_code: string;
    questions: { question_id: string; marks: string; negative_marks_override: string | null }[];
  }[];
};

export type MarkingScheme = { code: string; name: string; rules: Record<string, unknown> };
export type Pattern = {
  id: number;
  exam_code: string;
  name: string;
  effective_from_year: number;
  duration_minutes: number;
  total_questions: number | null;
  total_marks: string | null;
  marking_scheme_code: string;
  is_verified: boolean;
};

// ---------------- admin: test review ----------------

export type ReviewQuestion = {
  id: number; // mock_test_question id
  number: number | null; // null when dropped
  section_index: number;
  section: string;
  question_public_id: string;
  code: string;
  bank_status: string;
  bank_version: number;
  type: QuestionType;
  stem: string;
  options: { position: number; content: string; is_correct: boolean }[];
  nat_answer_min: string | null;
  nat_answer_max: string | null;
  nat_unit: string | null;
  solution: string | null;
  subject: string;
  topic: string | null;
  marks: string;
  negative_marks: string;
  removal: "drop" | "bonus" | null;
  removed_note: string | null;
  removed_at: string | null;
  answered: number;
  correct: number;
  correct_rate: number | null;
  open_reports: number;
  total_reports: number;
  reports: { id: number; reason: string; comment: string | null; created_at: string }[];
  bank_differs: boolean;
};

export type TestReview = {
  id: number;
  slug: string;
  title: string;
  exam_code: string;
  exam_name: string;
  kind: TestKind;
  status: TestStatus;
  is_free: boolean;
  duration_minutes: number;
  release_at: string | null;
  answer_key_release_at: string | null;
  published_at: string | null;
  created_at: string;
  updated_at: string | null;
  open_now: boolean;
  answers_released: boolean;
  sections: string[];
  stats: {
    finished_attempts: number; students: number; in_progress: number; average_score: string | null;
    highest_score: string | null; max_score: string; questions: number; dropped: number; bonus: number;
    open_reports: number;
  };
  questions: ReviewQuestion[];
};

export type FixRequest = {
  stem?: string;
  options?: { content: string; is_correct: boolean }[];
  nat_answer_min?: string | null;
  nat_answer_max?: string | null;
  solution?: string;
  change_note?: string;
  close_reports?: boolean;
  reply?: string;
};

export type FixResult = {
  tests_updated: string[]; tests_skipped: string[]; attempts_remarked: number; reports_closed: number;
  warnings: string[]; question_status: string;
};

export type RemoveResult = { removed: boolean; attempts_remarked: number; reports_closed: number };

const json = (method: string, body: unknown): RequestInit => ({ method, body: JSON.stringify(body) });

export const adminTests = {
  list: (params: Record<string, string>) => {
    const qs = new URLSearchParams(Object.entries(params).filter(([, v]) => v));
    return call<AdminTestSummary[]>(`/admin/tests?${qs}`);
  },
  get: (id: number | string) => call<AdminTest>(`/admin/tests/${id}`),
  create: (body: TestDetails) => call<AdminTest>("/admin/tests", json("POST", body)),
  generate: (body: GenerateRequest) => call<AdminTest>("/admin/tests/generate", json("POST", body)),
  update: (id: number, body: TestDetails) => call<AdminTest>(`/admin/tests/${id}`, json("PUT", body)),
  setSections: (id: number, body: SectionsRequest) => call<AdminTest>(`/admin/tests/${id}/sections`, json("PUT", body)),
  action: (id: number, action: "publish" | "unpublish" | "archive") =>
    call<AdminTest>(`/admin/tests/${id}/status`, json("POST", { action })),
  remove: (id: number) => call<void>(`/admin/tests/${id}`, { method: "DELETE" }),
  /** Every question with its answer, how students did on it and their reports. */
  review: (id: number | string) => call<TestReview>(`/admin/tests/${id}/review`),
  /** Correct the question everywhere it is used and re-mark finished attempts. */
  fixQuestion: (id: number, mqId: number, body: FixRequest) =>
    call<FixResult>(`/admin/tests/${id}/questions/${mqId}/fix`, json("POST", body)),
  /** Drop a faulty question, give it as a bonus, or restore it. */
  removeQuestion: (id: number, mqId: number, mode: "drop" | "bonus" | "restore", note?: string) =>
    call<RemoveResult>(`/admin/tests/${id}/questions/${mqId}/remove`, json("POST", { mode, note: note || null })),
  schemes: () => call<MarkingScheme[]>("/admin/marking-schemes"),
  patterns: (exam?: string) => call<Pattern[]>(`/admin/patterns${exam ? `?exam=${exam}` : ""}`),
};

// ---------------- student ----------------

export type TestCard = {
  slug: string;
  title: string;
  exam_code: string;
  exam_name: string;
  kind: TestKind;
  is_free: boolean;
  duration_minutes: number;
  question_count: number;
  total_marks: string;
  sections: string[];
  pyq_year: number | null;
  paper?: string | null;
  subject?: string | null;
  topic?: string | null;
  in_progress_attempt: string | null;
  attempts: number;
  best_score: string | null;
  last_attempt: string | null;
  locked: boolean;
  unlock_with: UnlockOption[];
  demo: DemoInfo | null;
};

export type UnlockOption = { slug: string; title: string; price_paise: number; is_free: boolean };
/** A full test's free demo, or (on a demo) the full test it comes from. */
export type DemoInfo = { slug: string; title: string; question_count: number; duration_minutes: number };

export type TestInfo = TestCard & {
  instructions: string | null;
  marking: { section: string; text: string }[];
  answer_key_release_at: string | null;
  full_test: DemoInfo | null;
  section_times?: [string, number][] | null;
};

export type PaperQuestion = {
  id: number;
  number: number;
  section_index: number;
  type: QuestionType;
  stem: string;
  options: { position: number; content: string }[];
  nat_unit: string | null;
  marks: string;
  negative_marks: string;
  /** The paper has a "not attempted" choice after the options, saved at this position (BPSC: option E). */
  skip_position?: number | null;
  blank_marks?: string; // marks lost when nothing is marked
  /** Hindi version (Hindi medium); options in the same order as the English ones. */
  hi?: HindiText | null;
};

/** A question in Hindi. English stays the reference text. */
export type HindiText = { stem: string; options: string[]; solution?: string | null };

export type SavedResponse = {
  question_id: number;
  selected: number[];
  nat_value: string | null;
  marked_for_review: boolean;
  visited: boolean;
  time_spent_seconds: number;
  seq: number;
};

export type Paper = {
  attempt_id: string;
  test_slug: string;
  test_title: string;
  exam_name: string;
  exam_code?: string;
  /** Questions with a Hindi version: the "View in" language switch shows when this is above 0. */
  hindi_questions?: number;
  /** Paused by the student: the clock stands still until it is resumed. */
  paused?: boolean;
  paused_at?: string | null;
  pauses_left?: number | null; // null: no limit
  status: AttemptStatus;
  server_time: string;
  started_at: string;
  deadline_at: string;
  sections: string[];
  questions: PaperQuestion[];
  responses: SavedResponse[];
  /** Separately timed tests: minutes per section, the open section, when its time runs out, seconds left per section. */
  section_minutes?: number[] | null;
  current_section?: number | null;
  section_deadline_at?: string | null;
  section_left_seconds?: number[] | null;
};

export type AnswerPayload = Omit<SavedResponse, "question_id"> & { question_id: number };

export type SaveResult = {
  saved: number; ignored: number; status: AttemptStatus; server_time: string; deadline_at: string;
  current_section?: number | null; section_deadline_at?: string | null; section_left_seconds?: number[] | null;
};

export type Breakdown = {
  name: string;
  questions: number;
  correct: number;
  incorrect: number;
  partial: number;
  unanswered: number;
  score: string;
  max_score: string;
  accuracy: number | null;
  time_seconds: number;
  level: "strong" | "average" | "weak" | "too_few" | null;
};

export type QuestionReview = {
  id: number;
  number: number;
  section: string;
  subject: string;
  topic: string | null;
  type: QuestionType;
  stem: string;
  options: { position: number; content: string }[];
  correct_positions: number[];
  nat_answer_min: string | null;
  nat_answer_max: string | null;
  nat_unit: string | null;
  selected: number[];
  nat_value: string | null;
  outcome: "correct" | "incorrect" | "partial" | "unanswered";
  marks: string;
  marks_awarded: string;
  time_spent_seconds: number;
  marked_for_review: boolean;
  solution: string | null;
  average_time_seconds: number | null;
  correct_rate: number | null;
  skip_position?: number | null; // the "not attempted" choice, when the paper has one
  bonus?: boolean; // the admin gave this question's marks to everyone
  difficulty?: Level | null; // measured from students' first attempts, or the author's level until enough have
  difficulty_source?: "students" | "author" | null;
  topper_outcome?: QuestionReview["outcome"] | null; // the best first attempt at this test
  topper_time_seconds?: number | null;
  topper_selected?: number[] | null;
  topper_nat_value?: string | null;
  hi?: HindiText | null;
  option_notes?: (string | null)[] | null; // theory questions: what each option means, why it is right or wrong
};

export type Level = "easy" | "medium" | "hard";

export type Comparison = {
  candidates: number;
  rank: number | null;
  percentile: number | null;
  counted_in_ranking: boolean;
  topper_score: string | null;
  average_score: string | null;
  average_time_seconds: number | null;
  score_distribution: { from: number; to: number; count: number; mine: boolean }[];
};

export type HistoryPoint = { attempt_id: string; submitted_at: string | null; score: string; max_score: string; percentage: number };

export type Result = {
  attempt_id: string;
  test_slug: string;
  test_title: string;
  full_test_slug: string | null;
  exam_name: string;
  status: AttemptStatus;
  attempt_number: number;
  started_at: string;
  submitted_at: string | null;
  released: boolean;
  answer_key_release_at: string | null;
  score: string | null;
  max_score: string | null;
  percentage: number | null;
  correct: number | null;
  incorrect: number | null;
  partial: number | null;
  unanswered: number | null;
  accuracy: number | null;
  time_taken_seconds: number | null;
  sections: Breakdown[];
  subjects: Breakdown[];
  topics: Breakdown[];
  strong_subjects: string[];
  weak_subjects: string[];
  comparison: Comparison | null;
  leaderboard?: LeaderRow[];
  practice?: PracticeTopic[];
  previous_attempts: HistoryPoint[];
  questions: QuestionReview[];
  difficulty?: Breakdown[]; // marks by easy / medium / hard
  topper_is_me?: boolean;
};

export type LeaderRow = { rank: number; name: string; score: string; time_seconds: number | null; me: boolean };
export type PracticeTest = { slug: string; title: string; questions_on_topic: number; done: boolean };
export type PracticeTopic = { topic: string; subject: string; score_percent: number; missed: number; tests: PracticeTest[] };

export type HistoryItem = {
  attempt_id: string;
  test_slug: string;
  test_title: string;
  exam_code: string;
  kind: TestKind;
  status: AttemptStatus;
  attempt_number: number;
  started_at: string;
  submitted_at: string | null;
  released: boolean;
  score: string | null;
  max_score: string | null;
  percentage: number | null;
  rank: number | null;
  candidates: number | null;
  percentile: number | null;
};

export type Performance = {
  attempts: HistoryItem[];
  subjects: { name: string; questions: number; attempted: number; correct: number; accuracy: number | null; level: string }[];
  tests_taken: number;
  average_percentage: number | null;
  best_percentage: number | null;
};

/** A test the student started and has not submitted (GET /attempts/unfinished). */
export type UnfinishedTest = {
  attempt_id: string;
  slug: string;
  title: string;
  exam_code: string;
  exam_name: string;
  paused: boolean;
  seconds_left: number;
  answered: number;
  question_count: number;
  started_at: string;
};

export const tests = {
  /** Tests started and not submitted, newest first; `exam`: only that exam's. */
  unfinished: (exam?: string) =>
    call<UnfinishedTest[]>(`/attempts/unfinished${exam ? `?exam=${encodeURIComponent(exam)}` : ""}`),
  list: (exam?: string) => call<TestCard[]>(`/tests${exam ? `?exam=${exam}` : ""}`),
  /** Every exam's tests, for the public pages, which show any exam (not only the student's own). */
  listAll: () => call<TestCard[]>("/tests?all=true"),
  info: (slug: string) => call<TestInfo>(`/tests/${slug}`),
  start: (slug: string) => call<Paper>(`/tests/${slug}/start`, { method: "POST" }),
  paper: (attemptId: string) => call<Paper>(`/attempts/${attemptId}`),
  save: (attemptId: string, answers: AnswerPayload[]) =>
    call<SaveResult>(`/attempts/${attemptId}/answers`, json("PUT", { answers })),
  submit: (attemptId: string, answers: AnswerPayload[]) =>
    call<Result>(`/attempts/${attemptId}/submit`, json("POST", { answers })),
  pause: (attemptId: string, answers: AnswerPayload[]) =>
    call<Paper>(`/attempts/${attemptId}/pause`, json("POST", { answers })),
  resume: (attemptId: string) => call<Paper>(`/attempts/${attemptId}/resume`, { method: "POST" }),
  switchSection: (attemptId: string, to: number, answers: AnswerPayload[]) =>
    call<Paper>(`/attempts/${attemptId}/section`, json("POST", { to, answers })),
  result: (attemptId: string) => call<Result>(`/attempts/${attemptId}/result`),
  performance: () => call<Performance>("/me/performance"),
  report: (attemptId: string, questionId: number, body: { reason: ReportReason; comment: string | null }) =>
    call<MyReport>(`/attempts/${attemptId}/questions/${questionId}/report`, json("POST", body)),
  myReports: (attemptId: string) => call<MyReport[]>(`/attempts/${attemptId}/reports`),
};

// ---------------- reporting a question ----------------

export type ReportReason = "unclear" | "wrong_options" | "wrong_answer" | "other";
export type ReportStatus = "open" | "fixed" | "rejected";

export const REASON_LABEL: Record<ReportReason, string> = {
  unclear: "The question is not clear",
  wrong_options: "An option is wrong, missing or repeated",
  wrong_answer: "The correct answer is wrong",
  other: "Something else",
};

export const REPORT_STATUS_LABEL: Record<ReportStatus, string> = {
  open: "Reported: we will check it",
  fixed: "Corrected after your report",
  rejected: "Checked: the question is correct",
};

export type MyReport = {
  question_id: number;
  reason: ReportReason;
  comment: string | null;
  status: ReportStatus;
  admin_reply: string | null;
  created_at: string;
};

export function duration(seconds: number | null | undefined): string {
  if (seconds == null) return "—";
  const h = Math.floor(seconds / 3600);
  const m = Math.floor((seconds % 3600) / 60);
  const s = seconds % 60;
  return h ? `${h} h ${m} min` : m ? `${m} min ${s ? `${s} s` : ""}`.trim() : `${s} s`;
}

export const num = (v: string | number | null | undefined) => (v == null ? "—" : String(Number(v)));
