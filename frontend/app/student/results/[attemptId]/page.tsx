"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import ExamGuard from "@/components/ExamGuard";
import { DistributionChart, PercentBars, TrendChart } from "@/components/Charts";
import MathText from "@/components/MathText";
import ReportQuestion from "@/components/ReportQuestion";
import { ApiError } from "@/lib/auth";
import { saved as savedApi } from "@/lib/practice";
import Icon from "@/components/Icon";
import { duration, num, tests, type Breakdown, type Level, type MyReport, type QuestionReview, type Result } from "@/lib/tests";

const LETTERS = "ABCDEFGH";
const LEVEL: Record<string, string> = { strong: "▲ Strong", average: "● Average", weak: "▼ Needs work", too_few: "Too few questions" };
const OUTCOME: Record<QuestionReview["outcome"], string> = {
  correct: "✓ Correct", incorrect: "✗ Wrong", partial: "◐ Partly correct", unanswered: "– Not answered",
};

function BreakdownTable({ rows, levels }: { rows: Breakdown[]; levels?: boolean }) {
  return (
    <div className="table-wrap">
      <table>
        <thead>
          <tr><th>Name</th><th>Questions</th><th>Correct</th><th>Wrong</th><th>Not answered</th><th>Marks</th><th>Accuracy</th><th>Time</th>{levels && <th>Level</th>}</tr>
        </thead>
        <tbody>
          {rows.map((r) => (
            <tr key={r.name}>
              <td>{r.name}</td><td>{r.questions}</td><td>{r.correct}{r.partial ? ` (+${r.partial} partly)` : ""}</td>
              <td>{r.incorrect}</td><td>{r.unanswered}</td><td>{num(r.score)} / {num(r.max_score)}</td>
              <td>{r.accuracy == null ? "—" : `${r.accuracy}%`}</td><td>{duration(r.time_seconds)}</td>
              {levels && <td className={`level ${r.level}`}>{LEVEL[r.level ?? "too_few"]}</td>}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

const LEVEL_NAME: Record<Level, string> = { easy: "Easy", medium: "Medium", hard: "Hard" };

function DifficultyTag({ q }: { q: QuestionReview }) {
  if (!q.difficulty) return null;
  const how = q.difficulty_source === "students"
    ? "Measured from how many students got it right, how many skipped it and how long they took"
    : "The question writer's estimate: it changes to a measured level once enough students have answered it";
  return <span className={`difficulty ${q.difficulty}`} title={how}>{LEVEL_NAME[q.difficulty]}{q.difficulty_source === "author" ? "*" : ""}</span>;
}

function answerText(q: QuestionReview, selected: number[] | null | undefined, nat: string | null | undefined) {
  if (q.skip_position != null && selected?.includes(q.skip_position)) return `${LETTERS[q.skip_position]} (not attempted)`;
  if (q.type === "NAT") return nat ?? "not answered";
  return selected && selected.length ? selected.map((p) => LETTERS[p]).join(", ") : "not answered";
}

/** Papers with a "not attempted" choice (BPSC): nothing was marked, so marks were cut. */
const leftBlank = (q: QuestionReview) => q.skip_position != null && q.outcome === "unanswered" && !q.selected.includes(q.skip_position);

function slowMedian(r: Result) {
  const times = r.questions.map((q) => q.time_spent_seconds).filter((t) => t > 0).sort((a, b) => a - b);
  return times.length ? times[Math.floor(times.length / 2)] : 0;
}

/** Questions that took much longer than usual: longer than the average student when there are enough students,
 *  otherwise much longer than this student's own usual time per question. */
function slowQuestions(r: Result, compare: boolean): QuestionReview[] {
  const median = slowMedian(r);
  return r.questions.filter((q) => {
    const t = q.time_spent_seconds;
    if (t < 60) return false;
    if (compare && q.average_time_seconds) return t > Math.max(1.5 * q.average_time_seconds, q.average_time_seconds + 45);
    return median > 0 && t >= 3 * median;
  }).sort((a, b) => b.time_spent_seconds - a.time_spent_seconds).slice(0, 10);
}

/** Comparisons with other students (leaderboard, score chart, "% got it right") need enough students to mean anything. */
const MIN_FOR_COMPARISON = 10;

function SaveButton({ attemptId, questionId, isSaved, onChange }: {
  attemptId: string; questionId: number; isSaved: boolean; onChange: (saved: boolean) => void;
}) {
  const [busy, setBusy] = useState(false);
  const toggle = () => {
    setBusy(true);
    (isSaved ? savedApi.unsave(attemptId, questionId) : savedApi.save(attemptId, questionId))
      .then(() => onChange(!isSaved)).catch(() => { /* keep the old state */ }).finally(() => setBusy(false));
  };
  return (
    <button type="button" className={`save-question${isSaved ? " saved" : ""}`} onClick={toggle} disabled={busy}
      aria-pressed={isSaved} title={isSaved ? "Remove from My saved questions" : "Save to revise later"}>
      <Icon name="star" size={16} /> {isSaved ? "Saved" : "Save"}
    </button>
  );
}

function Review({ q, attemptId, report, onReported, compare, topperIsMe, isSaved, onSaved }: {
  q: QuestionReview; attemptId: string; report?: MyReport; onReported: (r: MyReport) => void; compare: boolean;
  topperIsMe: boolean; isSaved: boolean; onSaved: (saved: boolean) => void;
}) {
  // Hindi medium: start in the language chosen on the exam screen; each question can be switched.
  const [inHindi, setInHindi] = useState(false);
  useEffect(() => { if (q.hi && localStorage.getItem("exam-lang") === "hi") setInHindi(true); }, [q.hi]);
  const hi = inHindi ? q.hi ?? null : null;
  return (
    <div className={`card review ${q.outcome}`} id={`q${q.number}`}>
      <div className="row-between">
        <span className="row-gap">
          <b>Question {q.number}</b>
          <SaveButton attemptId={attemptId} questionId={q.id} isSaved={isSaved} onChange={onSaved} />
        </span>
        <span className="small">
          <DifficultyTag q={q} />{" "}
          <span className={`outcome ${q.outcome}`}>{leftBlank(q) ? "– Left blank" : OUTCOME[q.outcome]}</span> · {Number(q.marks_awarded) > 0 ? "+" : ""}{num(q.marks_awarded)} / {num(q.marks)}
          {q.marked_for_review && " · marked for review"}
          {q.bonus && <> · <span className="badge free" title="This question was found faulty: everyone gets its full marks">Bonus marks</span></>}
        </span>
      </div>
      <div className="muted small">{q.subject}{q.topic ? ` › ${q.topic}` : ""} · {q.section}</div>
      <ReportQuestion attemptId={attemptId} questionId={q.id} number={q.number} report={report} onReported={onReported} />
      {q.hi && (
        <button type="button" className="button secondary small lang-toggle" onClick={() => setInHindi(!inHindi)}>
          {inHindi ? "View in English" : "हिन्दी में देखें"}</button>
      )}
      <MathText text={hi ? hi.stem : q.stem} lang={hi ? "hi" : undefined} />
      {q.type === "NAT" ? (
        <p>
          Your answer: <b>{q.nat_value ?? "not answered"}</b>{q.nat_unit ? ` ${q.nat_unit}` : ""} · Correct:{" "}
          <b>{q.nat_answer_min === q.nat_answer_max ? num(q.nat_answer_min) : `${num(q.nat_answer_min)} to ${num(q.nat_answer_max)}`}</b>
          {q.nat_unit ? ` ${q.nat_unit}` : ""}
        </p>
      ) : (
        <ul className="review-options">
          {q.options.map((o) => {
            const right = q.correct_positions.includes(o.position);
            const mine = q.selected.includes(o.position);
            return (
              <li key={o.position} className={`${right ? "right" : ""} ${mine && !right ? "wrong" : ""}`}>
                <span className="option-letter">({LETTERS[o.position]})</span>
                <div className="option-body">
                  <MathText text={hi?.options[o.position] ?? o.content} />
                  {q.option_notes?.[o.position] && (
                    <div className="option-note small"><MathText text={q.option_notes[o.position]!} /></div>
                  )}
                </div>
                <span className="small tag">{right && "Correct answer"}{right && mine && " · "}{mine && "Your answer"}</span>
              </li>
            );
          })}
          {q.skip_position != null && (
            <li>
              <span className="option-letter">({LETTERS[q.skip_position]})</span>
              <div className="option-body">Not attempted</div>
              <span className="small tag">{q.selected.includes(q.skip_position) && "Your answer"}</span>
            </li>
          )}
        </ul>
      )}
      <p className="muted small">
        Your time {duration(q.time_spent_seconds)}
        {compare && q.average_time_seconds != null && <> · average {duration(q.average_time_seconds)}</>}
        {compare && q.correct_rate != null && <> · {q.correct_rate}% of students got it right</>}
      </p>
      {compare && q.topper_outcome && !topperIsMe && (
        <p className="topper-line small">
          <Icon name="award" size={15} /> Topper: <b>{answerText(q, q.topper_selected, q.topper_nat_value)}</b>{" "}
          <span className={`outcome ${q.topper_outcome}`}>({OUTCOME[q.topper_outcome].slice(2).toLowerCase()})</span>{" "}
          in {duration(q.topper_time_seconds ?? 0)} · you: <b>{answerText(q, q.selected, q.nat_value)}</b> in {duration(q.time_spent_seconds)}
        </p>
      )}
      {q.solution ? (
        <details>
          <summary>Solution</summary>
          <MathText text={hi?.solution ?? q.solution} lang={hi?.solution ? "hi" : undefined} />
        </details>
      ) : <p className="muted small">No worked solution for this question yet.</p>}
    </div>
  );
}

export default function ResultPage() {
  const { attemptId } = useParams<{ attemptId: string }>();
  const [r, setR] = useState<Result | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [filter, setFilter] = useState<"all" | QuestionReview["outcome"] | "marked" | "saved" | Level | "slow">("all");
  const [reports, setReports] = useState<Record<number, MyReport>>({});
  const [savedIds, setSavedIds] = useState<Set<number>>(new Set());

  useEffect(() => {
    tests.result(attemptId).then(setR).catch((err) => setError(err instanceof ApiError ? err.message : "Could not load the result."));
    savedApi.inAttempt(attemptId).then((ids) => setSavedIds(new Set(ids))).catch(() => {});
    tests.myReports(attemptId).then((rs) => setReports(Object.fromEntries(rs.map((x) => [x.question_id, x])))).catch(() => {});
  }, [attemptId]);

  if (!r) return error ? <p className="error">{error}</p> : <p className="muted">Loading…</p>;

  const head = (
    <>
      <p className="muted breadcrumb"><Link href="/student/performance">My results</Link> › {r.test_title}</p>
      <h1>{r.test_title}</h1>
      {r.full_test_slug && (
        <div className="demo-banner">
          <div><b>That was the free demo.</b> Attempt every question of the full test, with solutions and analysis.</div>
          <Link className="button small" href={`/student/tests/${r.full_test_slug}`}>See the full test →</Link>
        </div>
      )}
      <p className="muted">
        {r.exam_name} · attempt {r.attempt_number} ·{" "}
        {r.status === "auto_submitted" ? "submitted automatically when time ran out" : "submitted"}{" "}
        {r.submitted_at && new Date(r.submitted_at).toLocaleString("en-IN")}
      </p>
    </>
  );
  if (!r.released) {
    return (
      <>
        {head}
        <div className="notice">
          Your answers are submitted and saved. Scores, the answer key and solutions will be published on{" "}
          <b>{r.answer_key_release_at ? new Date(r.answer_key_release_at).toLocaleString("en-IN") : "the release date"}</b>.
        </div>
        <p><Link href="/student/tests">Back to mock tests</Link></p>
      </>
    );
  }

  const c = r.comparison!;
  const compare = c.candidates >= MIN_FOR_COMPARISON;
  const slow = slowQuestions(r, compare);
  const blanks = r.questions.filter(leftBlank);
  const slowIds = new Set(slow.map((q) => q.id));
  const matches = (q: QuestionReview, f: typeof filter) => f === "all" || (f === "saved" ? savedIds.has(q.id)
    : f === "marked" ? q.marked_for_review : f === "slow" ? slowIds.has(q.id)
    : f === "easy" || f === "medium" || f === "hard" ? q.difficulty === f : q.outcome === f);
  const shown = r.questions.filter((q) => matches(q, filter));
  const showQuestion = (n: number) => {
    setFilter("all");
    setTimeout(() => document.getElementById(`q${n}`)?.scrollIntoView({ behavior: "smooth", block: "start" }), 50);
  };

  return (
    <>
      <ExamGuard active exam={false} />
      {head}
      <div className="stats">
        <div className="stat"><span>Score</span><b>{num(r.score)} <small>/ {num(r.max_score)}</small></b><span>{r.percentage}%</span></div>
        {compare ? (
          <div className="stat"><span>Rank{c.counted_in_ranking ? "" : " (if ranked)"}</span><b>{c.rank ?? "—"} <small>/ {c.candidates}</small></b><span>{c.percentile == null ? "" : `${c.percentile} percentile`}</span></div>
        ) : (
          <div className="stat"><span>Rank</span><b>—</b><span>shown once {MIN_FOR_COMPARISON} students have taken this test</span></div>
        )}
        <div className="stat"><span>Accuracy</span><b>{r.accuracy == null ? "—" : `${r.accuracy}%`}</b><span>{r.correct} right · {r.incorrect} wrong{r.partial ? ` · ${r.partial} partly` : ""} · {r.unanswered} skipped</span></div>
        <div className="stat"><span>Time taken</span><b>{duration(r.time_taken_seconds)}</b><span>{compare ? `average ${duration(c.average_time_seconds)}` : ""}</span></div>
      </div>
      {blanks.length > 0 && (
        <div className="notice"><b>{blanks.length} {blanks.length === 1 ? "question was" : "questions were"} left blank: {num(String(blanks.reduce((sum, q) => sum + Number(q.marks_awarded), 0).toFixed(2)))} marks.</b>{" "}
          In this exam 1/3 mark is cut for every blank question. Choose the last option, “Not attempted”, when you do not want to answer: it costs nothing.</div>
      )}
      {compare && r.topper_is_me && c.counted_in_ranking && <div className="notice"><Icon name="award" size={16} /> <b>You are the topper of this test so far.</b> Your answers and times are what others are compared with.</div>}
      {compare && !c.counted_in_ranking && <p className="hint">This is a repeat attempt: only each student's first attempt is ranked. The rank shows where this score would place.</p>}

      {(r.strong_subjects.length > 0 || r.weak_subjects.length > 0) && (
        <div className="grid two">
          <div className="card"><h3>▲ Strong subjects</h3><p>{r.strong_subjects.join(", ") || "None yet: 70% of a subject's marks makes it strong."}</p></div>
          <div className="card"><h3>▼ Subjects to work on</h3><p>{r.weak_subjects.join(", ") || "None below 40% of the marks. Well done."}</p></div>
        </div>
      )}

      {(r.practice?.length ?? 0) > 0 && (
        <>
          <h2>Practise your weak topics</h2>
          <div className="grid two practice-list">
            {r.practice!.map((p) => (
              <div className="card" key={p.topic + p.subject}>
                <h3>{p.topic}</h3>
                <p className="muted small">{p.subject} · {p.score_percent}% of the marks · {p.missed} missed</p>
                {p.tests.length > 0 ? (
                  <ul>
                    {p.tests.map((t) => (
                      <li key={t.slug}>
                        <Link href={`/student/tests/${t.slug}`}>{t.title}</Link>{" "}
                        <span className="muted small">({t.questions_on_topic} question{t.questions_on_topic === 1 ? "" : "s"} on this topic{t.done ? ", taken before" : ""})</span>
                      </li>
                    ))}
                  </ul>
                ) : (
                  <p className="small">No chapter test on this topic yet: revise it from the solutions below.</p>
                )}
              </div>
            ))}
          </div>
        </>
      )}

      {compare && (<>
      <h2>Compared with other students</h2>
      <div className="grid two">
        <div className="card">
          <table>
            <tbody>
              <tr><th>Your score</th><td>{num(r.score)}</td></tr>
              <tr><th>Highest score</th><td>{num(c.topper_score)}</td></tr>
              <tr><th>Average score</th><td>{num(c.average_score)}</td></tr>
              <tr><th>Students ranked</th><td>{c.candidates}</td></tr>
            </tbody>
          </table>
          <p className="hint">Rank and percentile are among the students who have taken this test on this site.</p>
        </div>
        <div className="card">
          <h3 className="small">Students by score (% of maximum marks)</h3>
          <DistributionChart buckets={c.score_distribution} />
        </div>
      </div>
      </>)}

      {compare && (r.leaderboard?.length ?? 0) > 0 && (
        <>
          <h2>Leaderboard</h2>
          <div className="card leaderboard">
            <table>
              <thead><tr><th>Rank</th><th>Student</th><th>Score</th><th>Time</th></tr></thead>
              <tbody>
                {r.leaderboard!.map((row, i) => (
                  <tr key={i} className={row.me ? "me" : undefined}>
                    <td>{row.rank <= 3 ? <span className={`medal medal-${row.rank}`}><Icon name="award" size={16} /> {row.rank}</span> : row.rank}</td>
                    <td>{row.name}{row.me ? " (you)" : ""}</td>
                    <td>{num(row.score)} / {num(r.max_score)}</td>
                    <td>{duration(row.time_seconds)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
            <p className="hint">Top 10 first attempts; ties go to the faster student. Names are shortened for privacy.</p>
          </div>
        </>
      )}

      {r.sections.length > 1 && (<><h2>Sections</h2><BreakdownTable rows={r.sections} /></>)}

      <h2>Subjects</h2>
      <div className="card">
        <PercentBars label="Accuracy by subject" rows={r.subjects.map((s) => ({ name: s.name, value: s.accuracy, note: s.level && s.level !== "too_few" ? LEVEL[s.level] : undefined }))} />
      </div>
      <BreakdownTable rows={r.subjects} levels />

      {r.topics.length > 0 && (<><h2>Topics</h2><BreakdownTable rows={r.topics} /></>)}

      {(r.difficulty?.length ?? 0) > 0 && (
        <>
          <h2>Easy, medium and hard questions</h2>
          <BreakdownTable rows={r.difficulty!.map((d) => ({ ...d, name: LEVEL_NAME[d.name as Level] ?? d.name }))} />
          <p className="hint">
            A question&apos;s level is measured from students&apos; first attempts: how many got it wrong (half the
            weight), how many skipped it (a fifth) and how long they took against the time the paper allows (the rest).
            Levels marked * are the question writer&apos;s estimate until enough students have answered.
            Losing marks on <b>easy</b> questions costs the most rank: get those right first.
          </p>
        </>
      )}

      {slow.length > 0 && (
        <>
          <h2>Questions where you spent too long</h2>
          <div className="card">
            <table>
              <thead><tr><th>Question</th><th>Your time</th><th>{compare ? "Average" : "Your usual"}</th>{compare && <th>Topper</th>}<th>Result</th></tr></thead>
              <tbody>
                {slow.map((q) => (
                  <tr key={q.id}>
                    <td><button type="button" className="linkish" onClick={() => showQuestion(q.number)}>Q{q.number}</button> <DifficultyTag q={q} /></td>
                    <td>{duration(q.time_spent_seconds)}</td>
                    <td>{compare ? duration(q.average_time_seconds ?? 0) : duration(slowMedian(r))}</td>
                    {compare && <td>{q.topper_time_seconds == null ? "—" : duration(q.topper_time_seconds)}</td>}
                    <td className={`outcome ${q.outcome}`}>{OUTCOME[q.outcome]}</td>
                  </tr>
                ))}
              </tbody>
            </table>
            <p className="hint">In the exam, move on after about twice the usual time and come back at the end. A slow
              question you still got wrong cost you twice: the marks and the time for others.</p>
          </div>
        </>
      )}

      {r.previous_attempts.length > 1 && (
        <>
          <h2>Your attempts at this test</h2>
          <div className="card">
            <TrendChart label="Score percentage in each attempt" points={r.previous_attempts.map((p, i) => ({ label: `Attempt ${i + 1}`, value: p.percentage }))} />
          </div>
        </>
      )}

      <h2>Questions and solutions</h2>
      <p className="muted small">Press <b>☆ Save</b> on any question to revise it later in{" "}
        <Link href="/student/saved">My saved questions</Link>.</p>
      <div className="filters">
        {(["all", "correct", "incorrect", "partial", "unanswered", "marked", "saved", "easy", "medium", "hard", "slow"] as const).map((f) => {
          const n = r.questions.filter((q) => matches(q, f)).length;
          if ((f === "partial" || f === "saved" || f === "slow" || f === "easy" || f === "medium" || f === "hard") && n === 0) return null;
          const label = f === "all" ? "All" : f === "marked" ? "Marked for review" : f === "saved" ? "★ Saved"
            : f === "slow" ? "Took too long" : f === "easy" || f === "medium" || f === "hard" ? LEVEL_NAME[f] : OUTCOME[f].slice(2);
          return (
            <button key={f} type="button" className={`chip${filter === f ? " active" : ""}${f === "easy" ? " chip-gap" : ""}`} onClick={() => setFilter(f)}>
              {label} ({n})
            </button>
          );
        })}
      </div>
      {shown.map((q) => (
        <Review key={q.number} q={q} attemptId={attemptId} report={reports[q.id]} compare={compare} topperIsMe={!!r.topper_is_me}
          onReported={(x) => setReports((all) => ({ ...all, [x.question_id]: x }))}
          isSaved={savedIds.has(q.id)}
          onSaved={(on) => setSavedIds((all) => { const next = new Set(all); if (on) next.add(q.id); else next.delete(q.id); return next; })} />
      ))}

      <p><Link className="button secondary" href={`/student/tests/${r.test_slug}`}>Take this test again</Link></p>
    </>
  );
}
