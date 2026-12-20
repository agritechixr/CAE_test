import type { Metadata } from "next";
import QuizDays from "@/components/QuizDays";
import Icon from "@/components/Icon";

export const metadata: Metadata = {
  title: "Daily quiz",
  description: "Five free previous-year Agricultural Engineering questions every day (GATE AG, ICAR PG, BPSC, RPSC), with answers and solutions.",
};

export default function DailyQuizPage() {
  return (
    <>
      <h1><Icon name="target" size={28} /> Daily quiz</h1>
      <p className="muted">Five previous-year questions from GATE AG, ICAR PG, BPSC, RPSC and other Agricultural
        Engineering exams, new every day at midnight. Free, no login needed. The last 7 days&apos; quizzes stay here.</p>
      <QuizDays />
    </>
  );
}
