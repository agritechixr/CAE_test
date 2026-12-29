"use client";

import Link from "next/link";
import { useParams, useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { useFreeOffer } from "@/lib/freeoffer";
import { enterFullscreen } from "@/components/ExamGuard";
import MathText from "@/components/MathText";
import { ApiError } from "@/lib/auth";
import { rupees } from "@/lib/series";
import { KIND_LABEL, num, tests, type TestInfo } from "@/lib/tests";
import Icon from "@/components/Icon";

const GENERAL = [
  "The timer is kept by the server: it keeps running if you close the page, and the test is submitted automatically when time is up.",
  "Answers are saved automatically every few seconds. If your internet drops, keep going: answers are kept on this device and sent when you are back online.",
  "Use the question palette to move between questions. Grey: not visited · Red: not answered · Green: answered · Purple: marked for review.",
  "A question that is answered and marked for review is evaluated. A question only marked for review, without an answer, is not.",
  "Numerical answer questions have no options: type the number (no negative marking unless stated).",
  "The test opens in full screen. Copying, selecting text, right-click and printing are turned off; trying them, or leaving full screen, shows a warning.",
];

export default function TestInstructions() {
  const { slug } = useParams<{ slug: string }>();
  const router = useRouter();
  const offer = useFreeOffer();
  const [info, setInfo] = useState<TestInfo | null>(null);
  const [agreed, setAgreed] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    tests.info(slug).then(setInfo).catch((err) => setError(err instanceof ApiError ? err.message : "Could not load the test."));
  }, [slug]);

  async function start() {
    setBusy(true);
    setError(null);
    enterFullscreen(); // needs this click; the exam screen asks again if it was refused
    try {
      const paper = await tests.start(slug);
      router.push(`/student/test/${paper.attempt_id}`);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not start the test.");
      setBusy(false);
    }
  }

  if (!info) return error ? (
    <div className="card">
      <p className="error">{error}</p>
      <p>Chapter tests were remade with 30 questions each, so an old link may not open. All the questions are in the new
        tests. <Link href="/student/tests?type=topic_wise">Open the chapter-wise tests</Link></p>
    </div>
  ) : <p className="muted">Loading…</p>;

  return (
    <>
      <p className="muted breadcrumb"><Link href="/student/tests">Mock tests</Link> › {info.title}</p>
      <h1>{info.title}</h1>
      {info.full_test && (
        <div className="demo-banner">
          <div>
            <b><Icon name="gift" size={17} /> Free demo</b>: {info.question_count} of the {info.full_test.question_count} questions of{" "}
            <Link href={`/student/tests/${info.full_test.slug}`}>{info.full_test.title}</Link>.
          </div>
          {info.unlock_with[0] && (
            <Link className="button small" href={`/series/${info.unlock_with[0].slug}`}>
              {offer ? "Open the full test free" : `Unlock the full test · ${rupees(info.unlock_with[0].price_paise)}`}
            </Link>
          )}
        </div>
      )}
      <p className="muted">
        {KIND_LABEL[info.kind]} · {info.exam_name} · {info.question_count} questions · {num(info.total_marks)} marks ·{" "}
        <b>{info.duration_minutes} minutes</b>
      </p>

      {info.section_times && (
        <>
          <h2>Section timing</h2>
          <p>Each section has its own time. You can switch between sections at any time: only the open section&apos;s
            clock runs, and the section you leave keeps its unused time for when you come back. When a section&apos;s
            time ends, the next section with time left opens by itself.</p>
          <ol>{info.section_times.map(([name, min]) => <li key={name}>{name}: <b>{min} minutes</b></li>)}</ol>
        </>
      )}

      <h2>Marking</h2>
      <ul>{info.marking.map((m) => <li key={m.section}><b>{m.section}:</b> {m.text}</li>)}</ul>
      {info.answer_key_release_at && new Date(info.answer_key_release_at) > new Date() && (
        <div className="notice">Scores, answers and solutions will be shown from {new Date(info.answer_key_release_at).toLocaleString("en-IN")}.</div>
      )}

      {info.instructions && (
        <>
          <h2>Instructions for this paper</h2>
          <div className="card"><MathText text={info.instructions} /></div>
        </>
      )}
      <h2>How the test works</h2>
      <ol>{GENERAL.map((g) => <li key={g}>{g}</li>)}</ol>

      <div className="card">
        {info.locked && !info.in_progress_attempt ? (
          <>
            <p>{offer ? <><Icon name="gift" size={17} /> This test is free for the first {offer.total} students.</>
              : <><Icon name="lock" size={17} /> This full test is part of a paid pack.</>}</p>
            <div className="actions">
              {info.unlock_with.map((u) => (
                <Link key={u.slug} className="button" href={`/series/${u.slug}`}>
                  {offer ? "Open every test free" : `Unlock with ${u.title} · ${u.is_free ? "free" : rupees(u.price_paise)}`}
                </Link>
              ))}
              {info.demo && (
                <Link className="button secondary" href={`/student/tests/${info.demo.slug}`}>
                  Try the free demo ({info.demo.question_count} questions)
                </Link>
              )}
            </div>
          </>
        ) : info.in_progress_attempt ? (
          <Link className="button" href={`/student/test/${info.in_progress_attempt}`} onClick={() => enterFullscreen()}>Resume the test</Link>
        ) : (
          <>
            <label className="check">
              <input type="checkbox" checked={agreed} onChange={(e) => setAgreed(e.target.checked)} />
              I have read the instructions. The timer starts when I click Start.
            </label>
            <p><button className="button" disabled={!agreed || busy} onClick={start}>{busy ? "Starting…" : "Start the test"}</button></p>
          </>
        )}
        {error && <p className="error" role="alert">{error}</p>}
      </div>
    </>
  );
}
