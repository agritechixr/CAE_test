"use client";

import { useEffect, useState } from "react";
import { ApiError } from "@/lib/auth";
import { LETTERS, quiz, type DailyQuiz, type QuizResult } from "@/lib/practice";
import { SITE_URL } from "@/lib/site";

/** Plain text for chat apps: no markdown emphasis, LaTeX dollars kept as written. */
function plain(s: string) {
  return s.replace(/\*\*(.+?)\*\*/g, "$1").replace(/!\[[^\]]*\]\([^)]*\)/g, "").replace(/\n{3,}/g, "\n\n").trim();
}

function dayIN(iso: string) {
  return new Date(iso + "T00:00:00").toLocaleDateString("en-IN", { day: "numeric", month: "long" });
}

/** Ready-to-paste posts for a Telegram or WhatsApp channel: today's question in the morning, the answer later. */
export default function DailyPostPage() {
  const [data, setData] = useState<DailyQuiz | null>(null);
  const [result, setResult] = useState<QuizResult | null>(null);
  const [pick, setPick] = useState(0);
  const [error, setError] = useState<string | null>(null);
  const [copied, setCopied] = useState<string | null>(null);

  useEffect(() => {
    (async () => {
      try {
        const d = await quiz.day(null);
        setData(d);
        setResult(await quiz.check(d.date, {}));
      } catch (err) {
        setError(err instanceof ApiError ? err.message : "Could not load today's quiz.");
      }
    })();
  }, []);

  if (error) return <p className="error" role="alert">{error}</p>;
  if (!data || !result) return <p className="muted">Loading…</p>;
  if (data.questions.length === 0) return <p className="muted">No quiz questions today.</p>;

  const q = data.questions[Math.min(pick, data.questions.length - 1)];
  const answer = result.answers.find((a) => a.id === q.id);
  const link = `${SITE_URL}/daily-quiz`;
  const morning = [
    `🌾 Daily quiz · ${dayIN(data.date)} · ${q.exam}`,
    "",
    plain(q.stem),
    "",
    ...q.options.map((o) => `${LETTERS[o.position]}) ${plain(o.content)}`),
    "",
    "Reply with your answer 👇",
    `Answer, solution and ${data.questions.length - 1} more questions (free, no sign-up): ${link}`,
  ].join("\n");
  const evening = answer ? [
    `✅ Answer to today's quiz (${dayIN(data.date)})`,
    "",
    plain(q.stem),
    "",
    `Correct option: ${LETTERS[answer.correct_position]}) ${plain(q.options.find((o) => o.position === answer.correct_position)?.content ?? "")}`,
    ...(answer.solution ? ["", plain(answer.solution)] : []),
    "",
    `Full-length mock tests on the real exam pattern: ${SITE_URL}/mock-tests`,
  ].join("\n") : "";

  async function copy(text: string, which: string) {
    await navigator.clipboard.writeText(text);
    setCopied(which);
    setTimeout(() => setCopied(null), 2000);
  }

  return (
    <>
      <h1>Admin · Daily post</h1>
      <p className="muted">
        Today&apos;s free quiz as posts for your Telegram or WhatsApp channel: post the question in the morning and the
        answer in the evening. Both link back to the site. The quiz changes every day at midnight (IST).
      </p>
      <div className="row">
        <label>Question to post{" "}
          <select value={pick} onChange={(e) => setPick(Number(e.target.value))}>
            {data.questions.map((x, i) => <option key={x.id} value={i}>{i + 1}. {x.exam}</option>)}
          </select>
        </label>
      </div>
      <h2>Morning: the question</h2>
      <textarea readOnly value={morning} rows={Math.min(18, morning.split("\n").length + 1)} style={{ width: "100%" }} />
      <button className="button small" onClick={() => copy(morning, "m")}>{copied === "m" ? "Copied ✓" : "Copy"}</button>
      <h2>Evening: the answer</h2>
      <textarea readOnly value={evening} rows={Math.min(18, evening.split("\n").length + 1)} style={{ width: "100%" }} />
      <button className="button small" onClick={() => copy(evening, "e")}>{copied === "e" ? "Copied ✓" : "Copy"}</button>
    </>
  );
}
