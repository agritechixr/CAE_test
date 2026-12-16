"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useCallback, useEffect, useMemo, useState } from "react";
import MathText from "@/components/MathText";
import RichField from "@/components/RichField";
import { ApiError } from "@/lib/auth";
import { adminTests, KIND_LABEL, num, type ReviewQuestion, type TestReview } from "@/lib/tests";

type Filter = "all" | "reported" | "low" | "removed" | "changed" | "no_solution";
const FILTERS: { key: Filter; label: string; test: (q: ReviewQuestion) => boolean }[] = [
  { key: "all", label: "All", test: () => true },
  { key: "reported", label: "Reported", test: (q) => q.open_reports > 0 },
  { key: "low", label: "Few got it right", test: (q) => q.answered >= 3 && (q.correct_rate ?? 0) < 30 },
  { key: "no_solution", label: "No solution", test: (q) => !q.solution?.trim() },
  { key: "changed", label: "Bank has a newer version", test: (q) => q.bank_differs },
  { key: "removed", label: "Dropped or bonus", test: (q) => q.removal !== null },
];
const LETTERS = "ABCDEFGH";
const REASON: Record<string, string> = {
  unclear: "Question not clear", wrong_options: "Options wrong", wrong_answer: "Answer wrong", other: "Other",
};
const when = (iso: string | null) =>
  iso ? new Date(iso).toLocaleString("en-IN", { day: "numeric", month: "short", year: "numeric", hour: "2-digit", minute: "2-digit" }) : "—";

/** Inline correction: text, options and answer, NAT range, solution (with screenshots). */
function FixForm({ test, q, onDone, onCancel }: {
  test: TestReview; q: ReviewQuestion; onDone: (msg: string) => void; onCancel: () => void;
}) {
  const [stem, setStem] = useState(q.stem);
  const [options, setOptions] = useState(q.options.map((o) => ({ content: o.content, is_correct: o.is_correct })));
  const [natMin, setNatMin] = useState(q.nat_answer_min ?? "");
  const [natMax, setNatMax] = useState(q.nat_answer_max ?? "");
  const [solution, setSolution] = useState(q.solution ?? "");
  const [note, setNote] = useState("");
  const [reply, setReply] = useState("");
  const [closeReports, setCloseReports] = useState(true);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const single = q.type === "MCQ";

  function mark(i: number, on: boolean) {
    setOptions(options.map((o, j) => ({ ...o, is_correct: single ? j === i : j === i ? on : o.is_correct })));
  }

  async function save(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      const r = await adminTests.fixQuestion(test.id, q.id, {
        stem, solution, change_note: note || undefined, close_reports: closeReports, reply: reply || undefined,
        ...(q.type === "NAT" ? { nat_answer_min: natMin || null, nat_answer_max: natMax || null } : { options }),
      });
      const parts = [`Saved; the question is ${r.question_status.replace("_", " ")}.`];
      if (r.tests_updated.length) parts.push(`Updated in ${r.tests_updated.length} test(s), ${r.attempts_remarked} attempt(s) re-marked.`);
      if (r.tests_skipped.length) parts.push(`Not copied into: ${r.tests_skipped.join(", ")}.`);
      if (r.reports_closed) parts.push(`${r.reports_closed} report(s) closed.`);
      if (r.warnings.length) parts.push(r.warnings.join(" "));
      onDone(parts.join(" "));
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not save.");
      setBusy(false);
    }
  }

  return (
    <form className="form fix-form" onSubmit={save}>
      <RichField label="Question" value={stem} onChange={setStem} required />
      {q.type === "NAT" ? (
        <div className="grid-3">
          <label>Answer from<input inputMode="decimal" required value={natMin} onChange={(e) => setNatMin(e.target.value)} /></label>
          <label>Answer to<input inputMode="decimal" required value={natMax} onChange={(e) => setNatMax(e.target.value)} /></label>
        </div>
      ) : (
        <fieldset>
          <legend>Options: tick the correct {single ? "one" : "ones"}</legend>
          {options.map((o, i) => (
            <div key={i} className="option-row">
              <span className="option-letter">{LETTERS[i]}</span>
              <input type={single ? "radio" : "checkbox"} name={`correct-${q.id}`} checked={o.is_correct}
                aria-label={`Option ${LETTERS[i]} is correct`} onChange={(e) => mark(i, e.target.checked)} />
              <textarea required value={o.content} rows={1}
                onChange={(e) => setOptions(options.map((x, j) => (j === i ? { ...x, content: e.target.value } : x)))} />
              <span />
            </div>
          ))}
          <p className="hint">The number of options stays the same: students&apos; answers are kept by option position.
            Drop the question if it needs a different set.</p>
        </fieldset>
      )}
      <RichField label="Solution (explanation shown with the answers)" value={solution} onChange={setSolution} rows={5}
        hint="Markdown and $LaTeX$. Paste a screenshot (Ctrl/Cmd+V) or use Insert image to explain with a picture." />
      <div className="grid-3">
        <label>What changed (kept in the question history)<input maxLength={500} value={note} onChange={(e) => setNote(e.target.value)} placeholder="Corrected answer key" /></label>
        <label>Reply to students who reported it<input maxLength={1000} value={reply} onChange={(e) => setReply(e.target.value)} placeholder="Thanks, the answer is now C." /></label>
      </div>
      {q.open_reports > 0 && (
        <label className="check"><input type="checkbox" checked={closeReports} onChange={(e) => setCloseReports(e.target.checked)} /> Close its {q.open_reports} open report(s) as fixed</label>
      )}
      <p className="hint">Saving corrects the question in the question bank, publishes it again and copies it into
        every published test that uses it; finished attempts are marked again.</p>
      {error && <p className="error" role="alert">{error}</p>}
      <div className="actions">
        <button className="button small" disabled={busy}>{busy ? "Saving…" : "Save correction"}</button>
        <button type="button" className="button small secondary" disabled={busy} onClick={onCancel}>Cancel</button>
      </div>
    </form>
  );
}

function QuestionCard({ test, q, onChanged }: { test: TestReview; q: ReviewQuestion; onChanged: (msg: string) => void }) {
  const [fixing, setFixing] = useState(false);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const draft = test.status === "draft";
  const tone = q.removal ? "partial" : q.open_reports > 0 ? "incorrect" : "";

  async function remove(mode: "drop" | "bonus" | "restore") {
    const ask = {
      drop: draft ? "Remove this question from the draft test?"
        : "Drop this question? It leaves the paper and the marking for everyone (scores and the maximum shrink). Optional note for students:",
      bonus: "Give this question as a bonus? Everyone gets its full marks, answered or not. Optional note for students:",
      restore: "Restore this question? It is marked normally again.",
    }[mode];
    let note: string | undefined;
    if (mode === "restore" || draft) {
      if (!window.confirm(ask)) return;
    } else {
      const answer = window.prompt(ask, "");
      if (answer === null) return;
      note = answer;
    }
    setBusy(true);
    setError(null);
    try {
      const r = await adminTests.removeQuestion(test.id, q.id, mode, note);
      onChanged(r.removed ? "Question removed from the draft." :
        `${mode === "restore" ? "Restored" : mode === "drop" ? "Dropped" : "Bonus given"}: ${r.attempts_remarked} attempt(s) re-marked` +
        (r.reports_closed ? `, ${r.reports_closed} report(s) closed.` : "."));
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not change it.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <article className={`card review ${tone}`} id={`q-${q.id}`}>
      <div className="row-between">
        <div className="report-q">
          <b>{q.number ? `Q${q.number}` : "Dropped"}</b>
          <span className="muted small">{q.section}</span>
          <Link className="qcode" href={`/admin/questions/${q.question_public_id}`}>{q.code}</Link>
          <span className="badge">{q.type}</span>
          {q.removal === "drop" && <span className="badge archived">Dropped</span>}
          {q.removal === "bonus" && <span className="badge in_review">Bonus</span>}
          {q.open_reports > 0 && <span className="report-state">{q.open_reports} open report{q.open_reports > 1 ? "s" : ""}</span>}
          {q.bank_differs && <span className="badge warn" title="The question bank has a different version from the copy in this test">Bank changed</span>}
          {q.bank_status !== "published" && <span className="badge in_review">Bank: {q.bank_status.replace("_", " ")}</span>}
        </div>
        <span className="muted small nowrap">+{num(q.marks)}{Number(q.negative_marks) ? ` / −${num(q.negative_marks)}` : ""}</span>
      </div>
      <p className="muted small">
        {q.subject}{q.topic ? ` › ${q.topic}` : ""} · {q.answered} answered
        {q.correct_rate !== null && <> · <b>{q.correct_rate}%</b> correct ({q.correct})</>}
        {q.total_reports > q.open_reports && ` · ${q.total_reports - q.open_reports} closed report(s)`}
      </p>
      {q.removed_note && <p className="notice small">Note to students: {q.removed_note}</p>}

      {fixing ? (
        <FixForm test={test} q={q} onCancel={() => setFixing(false)} onDone={(m) => { setFixing(false); onChanged(m); }} />
      ) : (
        <>
          <MathText text={q.stem} />
          {q.type === "NAT" ? (
            <p>Answer: <b>{q.nat_answer_min === q.nat_answer_max ? q.nat_answer_min : `${q.nat_answer_min} to ${q.nat_answer_max}`}</b>{q.nat_unit ? ` ${q.nat_unit}` : ""}</p>
          ) : (
            <ul className="review-options">
              {q.options.map((o) => (
                <li key={o.position} className={o.is_correct ? "right" : ""}>
                  <b>{LETTERS[o.position]}</b>
                  <MathText text={o.content} />
                  {o.is_correct && <span className="tag">✓ correct</span>}
                </li>
              ))}
            </ul>
          )}
          <details>
            <summary>{q.solution?.trim() ? "Solution" : "No solution yet"}</summary>
            {q.solution?.trim() ? <MathText text={q.solution} /> : <p className="muted small">Use “Correct it” to write one or paste a screenshot.</p>}
          </details>
        </>
      )}

      {q.reports.length > 0 && !fixing && (
        <ul className="report-list">
          {q.reports.map((r) => (
            <li key={r.id} className="small"><b>{REASON[r.reason] ?? r.reason}</b>{r.comment ? `: “${r.comment}”` : ""} <span className="muted">· {when(r.created_at)}</span></li>
          ))}
          {q.open_reports > q.reports.length && <li className="small muted"><Link href="/admin/reports">All reports…</Link></li>}
        </ul>
      )}

      {error && <p className="error" role="alert">{error}</p>}
      {!fixing && (
        <div className="actions">
          {q.removal !== "drop" && <button className="button small" disabled={busy} onClick={() => setFixing(true)}>Correct it</button>}
          <Link className="button small secondary" href={`/admin/questions/${q.question_public_id}`}>Open in editor</Link>
          {q.removal === null && <button className="button small danger" disabled={busy} onClick={() => remove("drop")}>{draft ? "Remove" : "Drop from test"}</button>}
          {q.removal === null && !draft && <button className="button small secondary" disabled={busy} onClick={() => remove("bonus")}>Give as bonus</button>}
          {q.removal !== null && <button className="button small secondary" disabled={busy} onClick={() => remove("restore")}>Restore</button>}
        </div>
      )}
    </article>
  );
}

/** Admin: every question of a test with its answer, how students did, reports, and fixes. */
export default function TestReviewPage() {
  const { id } = useParams<{ id: string }>();
  const [test, setTest] = useState<TestReview | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);
  const [filter, setFilter] = useState<Filter>("all");
  const [section, setSection] = useState("");
  const [search, setSearch] = useState("");

  const load = useCallback(async () => {
    try {
      setTest(await adminTests.review(id));
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Could not load the test.");
    }
  }, [id]);
  useEffect(() => { load(); }, [load]);

  const shown = useMemo(() => {
    if (!test) return [];
    const f = FILTERS.find((x) => x.key === filter)!;
    const needle = search.trim().toLowerCase();
    return test.questions.filter((q) => f.test(q) && (section === "" || q.section === section) &&
      (!needle || q.stem.toLowerCase().includes(needle) || q.code.toLowerCase().includes(needle) ||
        String(q.number) === needle));
  }, [test, filter, section, search]);

  if (error && !test) return <p className="error" role="alert">{error}</p>;
  if (!test) return <p className="muted">Loading…</p>;
  const s = test.stats;
  const changed = (msg: string) => { setNotice(msg); load(); };

  return (
    <>
      <p className="muted breadcrumb">
        <Link href="/admin/tests">Mock tests</Link> › <Link href={`/admin/tests/${test.id}`}>{test.title}</Link> › Review
      </p>
      <div className="row-between">
        <h1>Review: {test.title}</h1>
        <span>
          <span className={`badge ${test.status}`}>{test.status}</span>{" "}
          {test.is_free && <span className="badge free">Free</span>}
        </span>
      </div>
      <p className="muted">{KIND_LABEL[test.kind]} · {test.exam_name} · {test.duration_minutes} min</p>

      <div className="stats">
        <div className="stat"><span>Finished attempts</span><b>{s.finished_attempts} <small>by {s.students} student{s.students === 1 ? "" : "s"}</small></b></div>
        <div className="stat"><span>Taking it now</span><b>{s.in_progress}</b></div>
        <div className="stat"><span>Average score</span><b>{s.average_score === null ? "—" : num(s.average_score)} <small>/ {num(s.max_score)}</small></b></div>
        <div className="stat"><span>Highest score</span><b>{s.highest_score === null ? "—" : num(s.highest_score)} <small>/ {num(s.max_score)}</small></b></div>
        <div className="stat"><span>Questions</span><b>{s.questions} <small>{s.dropped ? `${s.dropped} dropped` : ""}{s.dropped && s.bonus ? ", " : ""}{s.bonus ? `${s.bonus} bonus` : ""}</small></b></div>
        <div className="stat"><span>Open reports</span><b>{s.open_reports}</b></div>
      </div>

      <details className="card" open>
        <summary>Schedule</summary>
        <table>
          <tbody>
            <tr><th>Published</th><td>{when(test.published_at)}</td></tr>
            <tr><th>Opens to students</th><td>{test.release_at ? when(test.release_at) : "As soon as it is published"} · {test.open_now ? "open now" : "not open"}</td></tr>
            <tr><th>Answers and scores shown</th><td>{test.answer_key_release_at ? when(test.answer_key_release_at) : "Right after submitting"} · {test.answers_released ? "shown now" : "hidden for now"}</td></tr>
            <tr><th>Access</th><td>{test.is_free ? "Free for logged-in students" : "In the exam's pack (paid)"}</td></tr>
            <tr><th>Sections</th><td>{test.sections.join(", ")}</td></tr>
          </tbody>
        </table>
        <p className="actions">
          <Link className="button small secondary" href={`/admin/tests/${test.id}`}>Change schedule and details</Link>
          {test.status === "published" && <Link className="button small secondary" href={`/student/tests/${test.slug}`}>Open the student page</Link>}
        </p>
      </details>

      {notice && <p className="notice" role="status">{notice}</p>}
      {error && <p className="error" role="alert">{error}</p>}

      <div className="status-tabs" role="tablist" aria-label="Show">
        {FILTERS.map((f) => {
          const n = test.questions.filter(f.test).length;
          return (
            <button key={f.key} role="tab" aria-selected={filter === f.key} className={filter === f.key ? "active" : ""}
              onClick={() => setFilter(f.key)}>{f.label} ({n})</button>
          );
        })}
      </div>
      <div className="filters">
        {test.sections.length > 1 && (
          <select aria-label="Section" value={section} onChange={(e) => setSection(e.target.value)}>
            <option value="">All sections</option>
            {test.sections.map((name) => <option key={name} value={name}>{name}</option>)}
          </select>
        )}
        <input type="search" aria-label="Search" placeholder="Search text, code or number" value={search}
          onChange={(e) => setSearch(e.target.value)} />
      </div>

      {shown.length === 0 ? <div className="card"><p className="muted">No questions here.</p></div> :
        shown.map((q) => <QuestionCard key={q.id} test={test} q={q} onChanged={changed} />)}
    </>
  );
}
