"use client";

import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { Suspense, useCallback, useEffect, useRef, useState } from "react";
import MathText from "@/components/MathText";
import RichField from "@/components/RichField";
import { ApiError } from "@/lib/auth";
import {
  catalog, flattenTopics, questions, STATUS_LABEL,
  type ExamAdmin, type Question, type QuestionSummary, type SubjectAdmin,
} from "@/lib/questions";

const BATCH = 50;
const LETTERS = "ABCDEFGH";
const errText = (e: unknown, fallback: string) => (e instanceof ApiError ? e.message : fallback);
const when = (iso: string) => new Date(iso).toLocaleString("en-IN", { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" });

type Filters = { exam: string; subject_id: string; topic_id: string; source: string; type: string; status: string; checked: string; q: string };

export default function CheckPage() {
  return <Suspense fallback={<p className="muted">Loading…</p>}><Checker /></Suspense>;
}

/**
 * Go through the bank one question at a time, seeing it as a student would with the answer and the
 * worked solution: mark it correct, correct it (text, options, answer, solution with pictures),
 * or delete (archive) it. Corrections reach every test that uses the question.
 */
function Checker() {
  const params = useSearchParams();
  const [subjects, setSubjects] = useState<SubjectAdmin[]>([]);
  const [exams, setExams] = useState<ExamAdmin[]>([]);
  const [filters, setFilters] = useState<Filters>({
    exam: params.get("exam") ?? "", subject_id: params.get("subject_id") ?? "", topic_id: "", source: params.get("source") ?? "",
    type: "", status: params.get("status") ?? "published", checked: params.get("checked") ?? "false", q: params.get("q") ?? "",
  });
  const [search, setSearch] = useState(filters.q);
  const [list, setList] = useState<QuestionSummary[]>([]);
  const [page, setPage] = useState(1);
  const [total, setTotal] = useState(0);
  const [progress, setProgress] = useState({ checked: 0, matching: 0 });
  const [index, setIndex] = useState(0);
  const [question, setQuestion] = useState<Question | null>(null);
  const [editing, setEditing] = useState(false);
  const [busy, setBusy] = useState(false);
  const [loading, setLoading] = useState(true);
  const [notice, setNotice] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const seen = useRef(new Set<string>());

  useEffect(() => {
    catalog.subjects().then(setSubjects).catch(() => setSubjects([]));
    catalog.exams().then(setExams).catch(() => setExams([]));
  }, []);

  const fetchBatch = useCallback(async (p: number) => {
    const data = await questions.list({ ...filters, sort: "code", page: p, page_size: BATCH });
    setTotal(data.total);
    setProgress({ checked: data.checked, matching: data.matching });
    return data;
  }, [filters]);

  // New filters: start again from the first question.
  useEffect(() => {
    let live = true;
    setLoading(true);
    seen.current = new Set();
    fetchBatch(1).then((data) => {
      if (!live) return;
      setList(data.items);
      setPage(1);
      setIndex(0);
      setError(null);
    }).catch((e) => live && setError(errText(e, "Could not load questions."))).finally(() => live && setLoading(false));
    return () => { live = false; };
  }, [fetchBatch]);

  const current = list[index];

  // The full question (options, answer, solution) for the one on screen.
  useEffect(() => {
    setEditing(false);
    if (!current) { setQuestion(null); return; }
    let live = true;
    seen.current.add(current.public_id);
    questions.get(current.public_id).then((q) => live && setQuestion(q))
      .catch((e) => live && setError(errText(e, "Could not load the question.")));
    return () => { live = false; };
  }, [current]);

  /** Next question; at the end of the batch, fetch more (skipping ones already seen in "not checked" mode). */
  const next = useCallback(async () => {
    setNotice(null);
    if (index + 1 < list.length) { setIndex(index + 1); return; }
    setLoading(true);
    try {
      // Checked questions drop out of the "not checked" list, so its pages move: read it from the start.
      let p = filters.checked === "false" ? 1 : page + 1;
      for (; ; p++) {
        const data = await fetchBatch(p);
        const fresh = data.items.filter((q) => !seen.current.has(q.public_id));
        if (fresh.length || data.items.length < BATCH) {
          if (fresh.length) { setList([...list, ...fresh]); setPage(p); setIndex(list.length); }
          else setNotice("That was the last question for these filters.");
          break;
        }
      }
    } catch (e) {
      setError(errText(e, "Could not load more questions."));
    } finally {
      setLoading(false);
    }
  }, [index, list, page, filters.checked, fetchBatch]);

  const previous = () => { setNotice(null); if (index > 0) setIndex(index - 1); };

  function replaceCurrent(q: Question) {
    setQuestion(q);
    setList((l) => l.map((x, i) => (i === index ? { ...x, ...q } : x)));
  }

  async function markCorrect() {
    if (!question || busy) return;
    setBusy(true);
    try {
      const wasChecked = Boolean(question.checked_at);
      replaceCurrent(await questions.check(question.public_id, true));
      if (!wasChecked) setProgress((p) => ({ ...p, checked: p.checked + 1 }));
      setBusy(false);
      await next();
    } catch (e) {
      setError(errText(e, "Could not mark it as checked."));
      setBusy(false);
    }
  }

  async function uncheck() {
    if (!question) return;
    setBusy(true);
    try {
      replaceCurrent(await questions.check(question.public_id, false));
      setProgress((p) => ({ ...p, checked: Math.max(0, p.checked - 1) }));
    } catch (e) {
      setError(errText(e, "Could not undo."));
    } finally {
      setBusy(false);
    }
  }

  async function remove() {
    if (!question) return;
    if (!window.confirm(`Delete ${question.code}?\n\nIt is archived: no new test will use it, tests that already have it keep their copy, and you can restore it later from the question page.`)) return;
    setBusy(true);
    try {
      replaceCurrent(await questions.changeStatus(question.public_id, "archive", "Deleted on the Check questions screen"));
      setBusy(false);
      await next();
      setNotice(`${question.code} deleted (archived).`);
    } catch (e) {
      setError(errText(e, "Could not delete it."));
      setBusy(false);
    }
  }

  async function restore() {
    if (!question) return;
    setBusy(true);
    try {
      replaceCurrent(await questions.changeStatus(question.public_id, "restore"));
      setNotice("Restored as a draft: correct it if needed, then publish it from the question page.");
    } catch (e) {
      setError(errText(e, "Could not restore it."));
    } finally {
      setBusy(false);
    }
  }

  // Keyboard: C correct and next, E edit, → skip, ← back.
  useEffect(() => {
    function onKey(e: KeyboardEvent) {
      const el = e.target as HTMLElement;
      if (editing || busy || e.metaKey || e.ctrlKey || e.altKey || ["INPUT", "TEXTAREA", "SELECT"].includes(el.tagName)) return;
      if (e.key === "c" || e.key === "C") { e.preventDefault(); markCorrect(); }
      else if ((e.key === "e" || e.key === "E") && question && question.status !== "archived") { e.preventDefault(); setEditing(true); }
      else if (e.key === "ArrowRight") { e.preventDefault(); next(); }
      else if (e.key === "ArrowLeft") { e.preventDefault(); previous(); }
    }
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  });

  function set(key: keyof Filters, value: string) {
    setNotice(null);
    setFilters((f) => ({ ...f, [key]: value, ...(key === "subject_id" ? { topic_id: "" } : {}) }));
  }

  const subject = subjects.find((s) => String(s.id) === filters.subject_id);
  const percent = progress.matching ? Math.round((100 * progress.checked) / progress.matching) : 0;

  return (
    <>
      <div className="row">
        <h1>Check questions</h1>
        <div className="actions">
          <Link href="/admin/questions" className="button secondary">Question list</Link>
        </div>
      </div>
      <p className="muted">
        Each question as students see it, with the answer and the worked solution. Mark it correct, correct it, or delete it.
        A correction is copied into every test that uses the question, and students&apos; results are re-marked.
      </p>

      <form className="filters" onSubmit={(e) => { e.preventDefault(); set("q", search.trim()); }}>
        <select value={filters.checked} onChange={(e) => set("checked", e.target.value)} aria-label="Checked">
          <option value="false">Not checked yet</option><option value="true">Already checked</option><option value="">All</option>
        </select>
        <select value={filters.exam} onChange={(e) => set("exam", e.target.value)} aria-label="Examination">
          <option value="">All examinations</option>
          {exams.map((x) => <option key={x.code} value={x.code}>{x.short_name}</option>)}
        </select>
        <select value={filters.subject_id} onChange={(e) => set("subject_id", e.target.value)} aria-label="Subject">
          <option value="">All subjects</option>
          {subjects.map((s) => <option key={s.id} value={s.id}>{s.name} ({s.question_count})</option>)}
        </select>
        {subject && (
          <select value={filters.topic_id} onChange={(e) => set("topic_id", e.target.value)} aria-label="Topic">
            <option value="">All topics</option>
            {flattenTopics(subject.topics).map((t) => <option key={t.id} value={t.id}>{t.label}</option>)}
          </select>
        )}
        <select value={filters.source} onChange={(e) => set("source", e.target.value)} aria-label="Source">
          <option value="">Any source</option>
          <option value="previous_year">Previous-year</option><option value="ai_generated">AI-generated</option><option value="original">Original</option>
        </select>
        <select value={filters.type} onChange={(e) => set("type", e.target.value)} aria-label="Type">
          <option value="">All types</option><option value="MCQ">MCQ</option><option value="MSQ">MSQ</option><option value="NAT">NAT</option>
        </select>
        <select value={filters.status} onChange={(e) => set("status", e.target.value)} aria-label="Status">
          <option value="">Any status</option>
          {Object.entries(STATUS_LABEL).map(([k, v]) => <option key={k} value={k}>{v}</option>)}
        </select>
        <input placeholder="Words, or a code such as ICPGAG22- or F1FM-" value={search} onChange={(e) => setSearch(e.target.value)} />
        <button className="button small">Search</button>
      </form>

      <div className="check-progress" aria-label="Progress">
        <div className="bar"><span style={{ width: `${percent}%` }} /></div>
        <span className="small">
          <b>{progress.checked.toLocaleString("en-IN")}</b> of {progress.matching.toLocaleString("en-IN")} checked ({percent}%)
          {filters.checked !== "" && <> · {total.toLocaleString("en-IN")} in this list</>}
        </span>
      </div>

      {error && <p className="error" role="alert">{error} <button className="link" onClick={() => setError(null)}>Dismiss</button></p>}
      {notice && <div className="notice">{notice}</div>}

      {loading && !question ? <p className="muted">Loading…</p> : !current ? (
        <div className="card">
          <p><b>No questions here.</b></p>
          <p className="muted">
            {filters.checked === "false" && progress.matching > 0 ? "Every question matching these filters is checked. " : "No question matches these filters. "}
            Change the filters to see others.
          </p>
        </div>
      ) : !question || question.public_id !== current.public_id ? <p className="muted">Loading…</p> : editing ? (
        <EditForm q={question} onCancel={() => setEditing(false)} onSaved={(msg, q) => {
          const wasChecked = Boolean(question.checked_at);
          replaceCurrent(q);
          if (!wasChecked) setProgress((p) => ({ ...p, checked: p.checked + 1 }));
          setEditing(false);
          setNotice(msg);
        }} />
      ) : (
        <QuestionView q={question} position={index + 1} />
      )}

      {question && current && question.public_id === current.public_id && !editing && (
        <div className="sticky-actions check-actions">
          <button className="button secondary" onClick={previous} disabled={index === 0 || busy} title="Previous (←)">← Previous</button>
          <button className="button secondary" onClick={() => next()} disabled={busy || loading} title="Skip (→)">Skip →</button>
          <span className="spacer" />
          {question.status === "archived" ? (
            <button className="button secondary" onClick={restore} disabled={busy}>Restore</button>
          ) : (
            <>
              <button className="button danger" onClick={remove} disabled={busy}>🗑 Delete</button>
              <button className="button secondary" onClick={() => setEditing(true)} disabled={busy} title="Edit (E)">✏️ Correct it</button>
            </>
          )}
          {question.checked_at && <button className="link small" onClick={uncheck} disabled={busy}>Mark not checked</button>}
          <button className="button" onClick={markCorrect} disabled={busy || question.status === "archived"} title="Correct (C)">
            ✓ It&apos;s correct{index + 1 < total || filters.checked === "false" ? ", next" : ""}
          </button>
        </div>
      )}
      <p className="muted small">Keys: <kbd>C</kbd> correct and next · <kbd>E</kbd> correct it · <kbd>→</kbd> skip · <kbd>←</kbd> back</p>
    </>
  );
}

function QuestionView({ q, position }: { q: Question; position: number }) {
  const correct = q.options.filter((o) => o.is_correct);
  return (
    <article className="card check-card">
      <div className="check-meta">
        <span className="muted small">#{position}</span>
        <code className="qcode">{q.code}</code>
        <span className="badge">{q.type}</span>
        <span className={`badge ${q.status}`}>{STATUS_LABEL[q.status]}</span>
        {q.source === "previous_year" && <span className="badge">PYQ{q.pyq_exam_code ? ` · ${q.pyq_exam_code} ${q.pyq_year ?? ""}` : ""}</span>}
        {q.source === "ai_generated" && <span className="badge warn">AI-generated</span>}
        {q.checked_at ? <span className="badge ok">✓ Checked {when(q.checked_at)}</span> : <span className="badge">Not checked</span>}
        <Link className="small" href={`/admin/questions/${q.public_id}`} target="_blank">Full editor ↗</Link>
      </div>
      <p className="muted small">
        {q.subject_name}{q.topic_name && <> › {q.topic_name}</>} · {q.difficulty} · {Number(q.default_marks)} mark{Number(q.default_marks) === 1 ? "" : "s"}
        {q.exam_codes.length > 0 && <> · {q.exam_codes.join(", ")}</>}
        {q.pyq_reference && <> · {q.pyq_reference}</>}
      </p>

      <div className="check-stem"><MathText text={q.stem} /></div>

      {q.type === "NAT" ? (
        <div className="check-answer">
          Answer: <b>{q.nat_answer_min === q.nat_answer_max ? q.nat_answer_min : `${q.nat_answer_min} to ${q.nat_answer_max}`}</b>
          {q.nat_unit && <> {q.nat_unit}</>}
        </div>
      ) : (
        <>
          <ol className="check-options">
            {q.options.map((o, i) => (
              <li key={o.position} className={o.is_correct ? "right" : undefined}>
                <span className="letter">{LETTERS[i]}</span>
                <span className="text"><MathText text={o.content} /></span>
                {o.is_correct && <span className="tick">✓ correct</span>}
              </li>
            ))}
          </ol>
          {correct.length === 0 && <p className="error">No option is marked correct.</p>}
        </>
      )}

      <div className="check-solution">
        <h3>Worked solution</h3>
        {q.solution?.trim() ? <MathText text={q.solution} /> : (
          <p className="muted">No solution yet. Use <b>Correct it</b> to write one; you can add pictures (upload or paste a screenshot).</p>
        )}
      </div>
    </article>
  );
}

function EditForm({ q, onCancel, onSaved }: { q: Question; onCancel: () => void; onSaved: (msg: string, q: Question) => void }) {
  const [stem, setStem] = useState(q.stem);
  const [options, setOptions] = useState(q.options.map((o) => ({ content: o.content, is_correct: o.is_correct })));
  const [natMin, setNatMin] = useState(q.nat_answer_min ?? "");
  const [natMax, setNatMax] = useState(q.nat_answer_max ?? "");
  const [solution, setSolution] = useState(q.solution ?? "");
  const [note, setNote] = useState("");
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
      const r = await questions.fix(q.public_id, {
        stem, solution, change_note: note || "Corrected on the Check questions screen",
        ...(q.type === "NAT" ? { nat_answer_min: natMin || null, nat_answer_max: natMax || null } : { options }),
      });
      const parts = [`Saved and counted as checked; the question is ${r.question_status.replace("_", " ")}.`];
      if (r.tests_updated.length) parts.push(`Updated in ${r.tests_updated.length} test(s); ${r.attempts_remarked} student attempt(s) re-marked.`);
      if (r.tests_skipped.length) parts.push(`Not copied into: ${r.tests_skipped.join(", ")}.`);
      if (r.reports_closed) parts.push(`${r.reports_closed} student report(s) closed.`);
      if (r.warnings.length) parts.push(r.warnings.join(" "));
      onSaved(parts.join(" "), await questions.get(q.public_id));
    } catch (err) {
      setError(errText(err, "Could not save."));
      setBusy(false);
    }
  }

  return (
    <form className="card check-card form" onSubmit={save}>
      <div className="check-meta"><code className="qcode">{q.code}</code><span className="badge">{q.type}</span><b>Correct this question</b></div>
      <RichField label="Question" value={stem} onChange={setStem} required rows={5} />
      {q.type === "NAT" ? (
        <div className="grid-2">
          <label>Lowest accepted answer<input required value={natMin} onChange={(e) => setNatMin(e.target.value)} inputMode="decimal" /></label>
          <label>Highest accepted answer<input required value={natMax} onChange={(e) => setNatMax(e.target.value)} inputMode="decimal" /></label>
        </div>
      ) : (
        <fieldset className="check-edit-options">
          <legend>Options: tick the correct {single ? "one" : "ones"}</legend>
          {options.map((o, i) => (
            <div key={i} className="option-row">
              <span className="option-letter">{LETTERS[i]}</span>
              <input type={single ? "radio" : "checkbox"} name="correct" checked={o.is_correct} aria-label={`Option ${LETTERS[i]} is correct`}
                     onChange={(e) => mark(i, e.target.checked)} />
              <textarea required value={o.content} rows={2}
                        onChange={(e) => setOptions(options.map((x, j) => (j === i ? { ...x, content: e.target.value } : x)))} />
              <span />
            </div>
          ))}
          <p className="hint">The number of options stays the same (students&apos; answers are stored by position). To change it, use the full editor.</p>
        </fieldset>
      )}
      <RichField label="Worked solution (students see it in their result analysis)" value={solution} onChange={setSolution} rows={7}
                 hint="Insert image uploads a picture; you can also paste a screenshot (Ctrl/Cmd+V)." />
      <label>What was wrong? (optional, kept in the question's history)
        <input maxLength={500} value={note} onChange={(e) => setNote(e.target.value)} placeholder="e.g. Answer key was B, should be C" />
      </label>
      {error && <p className="error" role="alert">{error}</p>}
      <div className="sticky-actions">
        <button className="button" disabled={busy}>{busy ? "Saving…" : "Save correction"}</button>
        <button type="button" className="button secondary" onClick={onCancel} disabled={busy}>Cancel</button>
      </div>
    </form>
  );
}
