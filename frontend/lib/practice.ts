// Saved questions (bookmarks from a test review) and the free daily quiz.
import { call } from "@/lib/auth";

export type Option = { position: number; content: string };

export type SavedItem = {
  id: number; saved_at: string; attempt_id: string | null; test_title: string; exam_name: string;
  subject: string | null; topic: string | null; type: "MCQ" | "MSQ" | "NAT"; stem: string; options: Option[];
  correct_positions: number[]; nat_answer_min: string | null; nat_answer_max: string | null; nat_unit: string | null;
  solution: string | null;
};
export type SavedPage = { items: SavedItem[]; total: number; subjects: Record<string, number> };

export type QuizQuestion = { id: string; exam: string; stem: string; options: Option[] };
export type DailyQuiz = { date: string; questions: QuizQuestion[] };
export type QuizAnswer = { id: string; chosen: number | null; correct_position: number; correct: boolean; solution: string | null };
export type QuizResult = { date: string; score: number; total: number; answers: QuizAnswer[] };

export const saved = {
  inAttempt: (attemptId: string) => call<number[]>(`/attempts/${attemptId}/saved`),
  save: (attemptId: string, questionId: number) =>
    call<void>(`/attempts/${attemptId}/questions/${questionId}/saved`, { method: "PUT" }),
  unsave: (attemptId: string, questionId: number) =>
    call<void>(`/attempts/${attemptId}/questions/${questionId}/saved`, { method: "DELETE" }),
  list: (subject: string | null, page = 1) =>
    call<SavedPage>(`/me/saved?page=${page}${subject ? `&subject=${encodeURIComponent(subject)}` : ""}`),
  remove: (id: number) => call<void>(`/me/saved/${id}`, { method: "DELETE" }),
};

export const quiz = {
  day: (date: string | null) => call<DailyQuiz>(`/daily-quiz${date ? `?date=${date}` : ""}`),
  days: () => call<string[]>("/daily-quiz/days"),
  check: (date: string, answers: Record<string, number | null>) =>
    call<QuizResult>("/daily-quiz/answers", { method: "POST", body: JSON.stringify({ date, answers }) }),
};

export const LETTERS = "ABCDEFGH";
