// Free things that need no sign-in: today's free GATE AG mock, ten questions to try, previous-year question pages.
import { API_URL } from "@/lib/api";
import { call } from "@/lib/auth";
import type { DailyQuiz, QuizResult } from "@/lib/practice";

export type DailyMock = {
  slug: string; title: string; exam_code: string; exam_name: string; kind: string; question_count: number;
  duration_minutes: number; opens_at: string; closes_at: string; open: boolean;
};

export type PyqExam = { code: string; name: string; short_name: string; years: { year: number; count: number }[] };
export type PyqRow = { id: string; number: number | null; type: string; stem: string };
export type PyqPaper = { code: string; short_name: string; name: string; year: number; questions: PyqRow[] };
export type PyqLink = { id: string; number: number | null };
export type PyqQuestion = {
  id: string; code: string; short_name: string; year: number; number: number | null; type: "MCQ" | "MSQ" | "NAT";
  stem: string; options: { position: number; content: string; is_correct: boolean }[];
  nat_answer_min: string | null; nat_answer_max: string | null; nat_unit: string | null; solution: string | null;
  prev: PyqLink | null; next: PyqLink | null;
};

export const free = {
  dailyMock: () => call<DailyMock | null>("/daily-mock"),
  tryTen: (code: string) => call<DailyQuiz>(`/try/${encodeURIComponent(code)}`),
  checkTen: (code: string, date: string, answers: Record<string, number | null>) =>
    call<QuizResult>(`/try/${encodeURIComponent(code)}/answers`, { method: "POST", body: JSON.stringify({ date, answers }) }),
};

/** Server side (pages rendered for search engines). */
async function get<T>(path: string): Promise<T | null> {
  const res = await fetch(`${API_URL}/api/v1${path}`, { cache: "no-store" });
  if (res.status === 404) return null;
  if (!res.ok) throw new Error(`API ${path} failed: ${res.status}`);
  return res.json() as Promise<T>;
}

/** Today's free mock, for a page made on the server (undefined: could not be read, the card asks again). */
export const dailyMockNow = () => get<DailyMock | null>("/daily-mock").catch(() => undefined);

export const pyq = {
  exams: () => get<PyqExam[]>("/pyq").then((r) => r ?? []),
  ids: () => get<string[]>("/pyq/ids").then((r) => r ?? []),
  paper: (code: string, year: number) => get<PyqPaper>(`/pyq/paper/${encodeURIComponent(code)}/${year}`),
  question: (id: string) => get<PyqQuestion>(`/pyq/q/${encodeURIComponent(id)}`),
};

/** "Q.12" or "" */
export const qNo = (n: number | null) => (n != null ? `Q.${n}` : "");

/** Question text as one short plain line (titles, descriptions, lists). */
export function plainLine(md: string, max = 150): string {
  const t = md.replace(/!\[[^\]]*\]\([^)]*\)/g, "[figure]").replace(/\$\$?([^$]*)\$\$?/g, "$1")
    .replace(/_{2,}/g, "\u0000").replace(/[*_`#>|]/g, " ").replace(/\\[a-zA-Z]+/g, " ").replace(/\u0000/g, "____")
    .replace(/\s+/g, " ").trim();
  return t.length <= max ? t : `${t.slice(0, max - 1).replace(/\s+\S*$/, "")}…`;
}
